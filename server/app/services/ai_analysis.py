# -*- coding: utf-8 -*-
"""趋势页「AI 一键分析」。

流程：gather_stats 采集区间数据 → 优先调 AI（OpenAI 兼容接口，输出 JSON）
→ 超时 / 余额不足 / 接口失败 / 未配 KEY 时自动回退本地规则分析，接口永不报错。
"""

import json
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.record import DailySummary, ExerciseRecord, StepRecord
from app.models.user import Goal, UserProfile
from app.services.calc import (
    calc_age,
    calc_bmi,
    calc_bmr,
    calc_body_fat_level,
    calc_daily_budget,
    calc_tdee,
    calc_waist_level,
    weekly_change_rate,
)
from app.services.summary import get_body_series, get_weight_series
from app.core.time import today_cn

logger = logging.getLogger(__name__)

# AI 输出长度约束，防止异常模型把页面撑爆
_MAX_TIP_LEN = 80
_MAX_LIST = 4


# ---------------------------------------------------------------- 数据采集
def gather_stats(db: Session, user_id: int, days: int) -> dict:
    """采集指定区间的体重 / 饮食 / 运动 / 步数 / 目标数据，供规则与 AI 共用。"""
    end = today_cn()
    start = end - timedelta(days=days - 1)

    pairs = get_weight_series(db, user_id, start, end)
    body = get_body_series(db, user_id, start, end)
    summaries = db.scalars(
        select(DailySummary).where(
            DailySummary.user_id == user_id,
            DailySummary.summary_date >= start,
            DailySummary.summary_date <= end,
        )
    ).all()
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    goal = db.scalar(select(Goal).where(Goal.user_id == user_id))

    current = pairs[-1][1] if pairs else None
    rate = weekly_change_rate(pairs)

    # 体型四维里的另外两维：体脂率 / 腰围（有记录的天才算，缺录不插值）
    gender = profile.gender if profile else 0
    bf_points = [(b["date"], b["body_fat"]) for b in body if b["body_fat"] is not None]
    waist_points = [(b["date"], b["waist_cm"]) for b in body if b["waist_cm"] is not None]
    body_fat = bf_points[-1][1] if bf_points else None
    body_fat_change = (
        round(bf_points[-1][1] - bf_points[0][1], 1) if len(bf_points) >= 2 else None
    )
    waist_cm = waist_points[-1][1] if waist_points else None
    waist_change = (
        round(waist_points[-1][1] - waist_points[0][1], 1)
        if len(waist_points) >= 2
        else None
    )
    body_fat_level, _ = calc_body_fat_level(body_fat, gender)
    waist_level, _ = calc_waist_level(waist_cm, gender)

    active_days = sum(
        1 for s in summaries if (s.meal_count or s.exercise_count or s.weight_kg)
    )
    completeness = round(active_days / days, 2)

    # 热量预算
    budget = None
    bmi = bmi_level = age = None
    if profile and profile.height_cm and current and profile.birthday:
        age = calc_age(profile.birthday)
        bmr = calc_bmr(profile.gender, current, float(profile.height_cm), age)
        tdee = calc_tdee(bmr, profile.activity_level)
        budget = calc_daily_budget(
            tdee, goal.daily_deficit if goal else 500, profile.gender, bmr
        )
        bmi, bmi_level = calc_bmi(current, float(profile.height_cm))

    hit_days = 0
    if budget:
        for s in summaries:
            intake = float(s.intake_kcal)
            if intake and abs(intake - budget) / budget <= 0.1:
                hit_days += 1
    hit_rate = round(hit_days / max(active_days, 1), 2)

    active_summaries = [s for s in summaries if s.meal_count or s.exercise_count]
    avg_intake = (
        sum(float(s.intake_kcal) for s in active_summaries) / len(active_summaries)
        if active_summaries
        else 0.0
    )
    avg_burn = (
        sum(float(s.burn_kcal) for s in active_summaries) / len(active_summaries)
        if active_summaries
        else 0.0
    )
    avg_protein = (
        sum(float(s.protein) for s in active_summaries) / len(active_summaries)
        if active_summaries
        else 0.0
    )

    # 运动：区间总时长与平均每日步数
    exercise_min = (
        db.scalar(
            select(func.coalesce(func.sum(ExerciseRecord.duration_min), 0)).where(
                ExerciseRecord.user_id == user_id,
                ExerciseRecord.record_date >= start,
                ExerciseRecord.record_date <= end,
            )
        )
        or 0
    )
    avg_steps = (
        db.scalar(
            select(func.coalesce(func.avg(StepRecord.steps), 0)).where(
                StepRecord.user_id == user_id,
                StepRecord.record_date >= start,
                StepRecord.record_date <= end,
            )
        )
        or 0
    )

    return {
        "days": days,
        "start": start,
        "end": end,
        "pairs": pairs,
        "current": current,
        "rate": rate,
        "active_days": active_days,
        "completeness": completeness,
        "budget": budget,
        "hit_rate": hit_rate,
        "avg_intake": avg_intake,
        "avg_burn": avg_burn,
        "avg_protein": avg_protein,
        "exercise_min": int(exercise_min),
        "avg_steps": int(avg_steps),
        "bmi": bmi,
        "bmi_level": bmi_level,
        "body_fat": body_fat,
        "body_fat_change": body_fat_change,
        "body_fat_level": body_fat_level,
        "body_fat_days": len(bf_points),
        "waist_cm": waist_cm,
        "waist_change": waist_change,
        "waist_level": waist_level,
        "waist_days": len(waist_points),
        "age": age,
        "profile": profile,
        "goal": goal,
    }


# ---------------------------------------------------------------- 本地规则
def rule_analysis(s: dict) -> dict:
    """纯规则引擎：评分、阶段判断、风险提醒、下一步建议。"""
    days = s["days"]
    rate = s["rate"]
    current = s["current"]
    active_days = s["active_days"]
    completeness = s["completeness"]
    hit_rate = s["hit_rate"]
    budget = s["budget"]
    profile, goal = s["profile"], s["goal"]

    # 趋势方向
    if rate is None:
        stage, trend_score = "数据不足，再记几天看看", 50
    elif rate <= -0.8:
        stage, trend_score = "掉重偏快，注意别掉肌肉", 70
    elif rate <= -0.2:
        stage, trend_score = "稳步下降，节奏很健康", 95
    elif rate < 0.2:
        stage, trend_score = "进入平台期，属于正常波动", 65
    else:
        stage, trend_score = "体重在回升，该复盘一下饮食了", 40

    score = int(trend_score * 0.5 + completeness * 100 * 0.25 + hit_rate * 100 * 0.25)

    risks: list[str] = []
    if s["avg_intake"] and s["avg_intake"] < 1200:
        risks.append(
            f"近 {days} 天日均摄入约 {s['avg_intake']:.0f} 千卡，偏低，长期不利于代谢"
        )
    if rate is not None and rate <= -1.0 and current:
        risks.append(f"每周约减 {abs(rate):.1f}kg，超过体重的 1%，建议放慢节奏")
    if active_days <= max(3, days // 4):
        risks.append(f"{days} 天里只记了 {active_days} 天，记录越完整，趋势越可信")
    if s["bmi"] and s["bmi"] >= 24:
        risks.append(
            f"当前 BMI {s['bmi']}，属于{s['bmi_level']}区间，建议把目标拆成小台阶"
        )
    if s["waist_cm"] and s["waist_level"] in ("偏高", "超标"):
        risks.append(
            f"腰围 {s['waist_cm']:.0f}cm 已{s['waist_level']}，"
            "内脏脂肪风险高，有氧和睡眠都得跟上"
        )
    if s["body_fat"] and s["body_fat_level"] == "肥胖":
        risks.append(
            f"体脂率 {s['body_fat']:.0f}% 偏高，光看体重会误判，建议控制在合理区间"
        )

    tips: list[str] = []
    if goal and goal.target_weight and current:
        gap = current - float(goal.target_weight)
        if gap > 0:
            tips.append(f"距目标还差 {gap:.1f}kg，按每周 0.5kg 的节奏约需 {int(gap / 0.5)} 周")
        else:
            tips.append("已完成目标，接下来重点是维持，别急着放松")
    if budget:
        tips.append(f"建议每日摄入约 {budget:.0f} 千卡，先保证蛋白质再谈缺口")
    if completeness < 0.6:
        tips.append("先把「每天称一次体重」坚持下来，单点数据的价值很有限")
    else:
        tips.append("记录习惯已经养成了，接下来关注热量缺口是否稳定")
    if s["avg_steps"] and s["avg_steps"] < 6000:
        tips.append(f"日均步数 {s['avg_steps']} 步偏低，日常多走 2000 步比一次猛练更管用")
    # 体重在降但体脂没跟着降 → 提醒保肌肉（两边都至少有两个点才有意义）
    if (
        rate is not None
        and rate <= -0.2
        and s["body_fat"] is not None
        and s["body_fat_change"] is not None
        and s["body_fat_change"] >= 0
    ):
        tips.append("体重在降但体脂没跟着降，蛋白质吃够、加点力量训练保住肌肉")

    return {
        "range_days": days,
        "score": score,
        "stage": stage,
        "summary": None,
        "risks": risks,
        "tips": tips,
        "metrics": {
            "record_days": active_days,
            "completeness": completeness,
            "budget_hit_rate": hit_rate,
            "weekly_rate": rate,
            "current_weight": current,
            "daily_budget": budget,
            "body_fat": s.get("body_fat"),
            "body_fat_level": s.get("body_fat_level"),
            "waist_cm": s.get("waist_cm"),
            "waist_level": s.get("waist_level"),
        },
        "source": "本地规则分析",
        "ai_fallback": False,
    }


# ---------------------------------------------------------------- AI 调用
def _build_prompt(s: dict) -> tuple[str, str]:
    """把区间数据压成一段紧凑的数字清单，让模型基于事实输出。"""
    days = s["days"]
    pairs = s["pairs"]
    goal, profile = s["goal"], s["profile"]

    weight_lines = "、".join(f"{d.strftime('%m-%d')} {w}kg" for d, w in pairs[-14:])
    if len(pairs) > 14:
        weight_lines = f"（共 {len(pairs)} 天，展示最近 14 天）" + weight_lines

    def _dim(label, latest, change, level, n, unit):
        if latest is None:
            return f"{label}：未记录"
        parts = [f"最近 {latest}{unit}"]
        if change is not None:
            parts.append(f"区间{'+' if change >= 0 else ''}{change}{unit}")
        if level:
            parts.append(level)
        parts.append(f"{n} 天")
        return f"{label}：{'，'.join(parts)}"

    body_lines = "；".join(
        [
            _dim("体脂率", s["body_fat"], s["body_fat_change"], s["body_fat_level"], s["body_fat_days"], "%"),
            _dim("腰围", s["waist_cm"], s["waist_change"], s["waist_level"], s["waist_days"], "cm"),
        ]
    )

    goal_lines = []
    if goal and goal.start_weight:
        goal_lines.append(f"起始体重 {float(goal.start_weight)}kg")
    if goal and goal.target_weight:
        goal_lines.append(f"目标体重 {float(goal.target_weight)}kg")
    profile_lines = []
    if profile:
        if profile.gender == 1:
            profile_lines.append("男")
        elif profile.gender == 2:
            profile_lines.append("女")
        if profile.height_cm:
            profile_lines.append(f"身高 {float(profile.height_cm)}cm")
        if s["age"]:
            profile_lines.append(f"{s['age']}岁")

    user_prompt = f"""以下是用户近 {days} 天的减重记录数据：
- 体重记录：{weight_lines or "无"}
- {body_lines}
- 区间变化：{round(pairs[-1][1] - pairs[0][1], 2) if len(pairs) >= 2 else "无"}kg
- 周均变化：{round(s["rate"], 2) if s["rate"] is not None else "无"}kg/周
- 记录天数：{s["active_days"]}/{days} 天
- 日均摄入：{s["avg_intake"]:.0f} 千卡；日均运动消耗：{s["avg_burn"]:.0f} 千卡
- 每日热量预算：{round(s["budget"]) if s["budget"] else "未测"} 千卡；预算达标率：{s["hit_rate"] * 100:.0f}%
- 区间运动总时长：{s["exercise_min"]} 分钟；日均步数：{s["avg_steps"]} 步
- 日均蛋白质：{s["avg_protein"]:.0f}g
- 当前体重：{s["current"] if s["current"] else "无"}kg；BMI：{s["bmi"] or "未测"}
- 个人信息：{"、".join(profile_lines) or "未填写"}
- 目标：{"、".join(goal_lines) or "未设置"}

请作为专业减重教练，基于以上数据输出分析。只输出 JSON 对象，不要多余文字，格式：
{{"score": 0到100的整数综合评分, "stage": "不超过12字的阶段判断", "summary": "一两句整体点评", "risks": ["风险提醒，最多4条，每条不超过60字"], "tips": ["下一步建议，最多4条，每条不超过60字"]}}
要求：结论必须有数据依据；语气鼓励但实事求是；没有数据支撑的方面不要编造。"""

    return (
        "你是一个专业的减重健康管理教练，根据用户的体重、饮食、运动数据做分析。"
        "始终使用简体中文，输出严格的 JSON。",
        user_prompt,
    )


def _clamp_ai_result(data: dict, days: int) -> dict:
    """清洗模型输出：字段缺失 / 类型不对时抛异常 → 走回退。"""
    score = int(round(float(data["score"])))
    score = max(0, min(100, score))
    stage = str(data["stage"]).strip()[:16]
    if not stage:
        raise ValueError("empty stage")
    summary = str(data.get("summary") or "").strip()[:200] or None
    risks = [str(x).strip()[:_MAX_TIP_LEN] for x in (data.get("risks") or []) if str(x).strip()]
    tips = [str(x).strip()[:_MAX_TIP_LEN] for x in (data.get("tips") or []) if str(x).strip()]
    return {
        "range_days": days,
        "score": score,
        "stage": stage,
        "summary": summary,
        "risks": risks[:_MAX_LIST],
        "tips": tips[:_MAX_LIST],
        "metrics": None,
        "source": "AI 输出",
        "ai_fallback": False,
    }


def ai_analysis(s: dict) -> dict | None:
    """调用 OpenAI 兼容接口。任何失败都返回 None（调用方回退本地规则）。"""
    if not settings.AI_API_KEY:
        return None

    system_prompt, user_prompt = _build_prompt(s)
    url = settings.AI_API_BASE.rstrip("/") + "/chat/completions"
    body = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 800,
        "response_format": {"type": "json_object"},
    }
    headers = {
        "Authorization": f"Bearer {settings.AI_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        # trust_env=False：云托管容器里没有代理环境变量，行为更可控
        with httpx.Client(timeout=settings.AI_TIMEOUT, trust_env=False) as client:
            resp = client.post(url, json=body, headers=headers)
            resp.raise_for_status()
            payload = resp.json()
        content = payload["choices"][0]["message"]["content"]
        # 兼容个别模型带 ```json 围栏
        content = content.strip().removeprefix("```json").removeprefix("```")
        content = content.removesuffix("```").strip()
        return _clamp_ai_result(json.loads(content), s["days"])
    except Exception:
        logger.warning("AI 分析失败，回退本地规则", exc_info=True)
        return None


# ---------------------------------------------------------------- 对外入口
def analyze(db: Session, user_id: int, days: int) -> dict:
    """一键分析入口：AI 优先，失败自动回退本地规则。"""
    s = gather_stats(db, user_id, days)
    result = ai_analysis(s)
    if result is None:
        return rule_analysis(s)
    return result
