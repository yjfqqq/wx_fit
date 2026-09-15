"""端到端冒烟测试：登录 → 写资料 → 设目标 → 记三类记录 → 读汇总与统计。

用法（后端已启动）：
    python scripts/smoke_test.py

注意（DEBUG 默认值改成 false 之后）：
这套用例会用假 code 登录，因此需要满足以下任一条件：
  - .env 里留空 WX_APPID / WX_SECRET —— 后端自动走 mock 一路通过；
  - 或 DEBUG=true 启动后端 —— 会开放 /auth/test-login 作为降级入口。
配了真实 AppID 又用 DEBUG=false 跑时，假 code 过不了真实微信校验，属预期行为。
"""

import json
import urllib.error
import urllib.request
from urllib.parse import quote

ROOT = "http://127.0.0.1:8000"
BASE = ROOT + "/api/v1"


def call(method, path, data=None, token=None):
    url = path if path.startswith("http") else BASE + path
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def show(title, status, body):
    ok = "PASS" if 200 <= status < 300 else "FAIL"
    print(f"[{ok}] {title} ({status})")
    print("     ", json.dumps(body, ensure_ascii=False)[:220])
    return 200 <= status < 300


def main():
    today = "2026-09-03"
    results = []

    results.append(show("健康检查", *call("GET", ROOT + "/health")))

    # 真实登录模式下假 code 会失败，自动降级用 DEBUG 测试登录
    s, login = call("POST", "/auth/login", {"code": "mock", "nickname": "测试用户"})
    if 200 <= s < 300:
        results.append(show("微信登录（mock 模式）", s, login))
    else:
        s, login = call("POST", "/auth/test-login")
        results.append(show("微信登录（降级为 DEBUG 测试登录）", s, login))
    if not (200 <= s < 300):
        print("登录失败，无法继续后续测试。按可能性排查：")
        print("  1) 后端没启动 —— curl " + ROOT + "/health 先看看通不通")
        print("  2) 已填真实 WX_APPID/WX_SECRET —— 假 code 过不了真实微信校验，")
        print("     这时请用 DEBUG=true 启动后端以开放 /auth/test-login")
        print("  3) 想完全离线跑 —— .env 里留空 WX_APPID/WX_SECRET，登录会自动走 mock")
        raise SystemExit(1)
    token = login["token"]

    s, _ = call(
        "PUT",
        "/auth/profile",
        {
            "gender": 1,
            "birthday": "1995-06-15",
            "height_cm": 175,
            "activity_level": 2,
        },
        token,
    )
    results.append(show("填写身体资料", s, call("GET", "/auth/me", token=token)[1]))

    s, goal = call(
        "PUT",
        "/auth/goal",
        {"start_weight": 80, "target_weight": 70, "daily_deficit": 500},
        token,
    )
    results.append(show("设置目标", s, goal))

    s, w = call(
        "POST",
        "/records/weight",
        {"weight_kg": 78.5, "record_date": today, "body_fat": 22.5, "waist_cm": 88.0},
        token,
    )
    results.append(show("记录体重（带体脂/腰围）", s, w))

    s, foods = call("GET", "/foods?keyword=jxr", token=token)
    results.append(show("搜索食物（拼音首字母 jxr）", s, foods))
    food_id = foods["items"][0]["id"] if foods.get("items") else None

    if food_id:
        s, meal = call(
            "POST",
            "/records/meal",
            {
                "record_date": today,
                "meal_type": 2,
                "food_id": food_id,
                "amount_g": 150,
            },
            token,
        )
        results.append(show("记录饮食（查库带出热量）", s, meal))

    s, meal2 = call(
        "POST",
        "/records/meal",
        {"record_date": today, "meal_type": 2, "title": "同事请的奶茶"},
        token,
    )
    results.append(show("记录饮食（快速记录，无热量）", s, meal2))

    s, exs = call("GET", "/exercises?keyword=" + quote("跑步"), token=token)
    ex_id = exs[0]["id"] if exs else None
    if ex_id:
        s, ex = call(
            "POST",
            "/records/exercise",
            {"record_date": today, "item_id": ex_id, "duration_min": 30},
            token,
        )
        results.append(show("记录运动（MET 估算消耗）", s, ex))

    results.append(show("今日总览", *call("GET", f"/summary?date={today}", token=token)))
    s, plan_data = call("GET", "/stats/plan", token=token)
    # 90 天内记过体脂/腰围 → plan 必须带最近值与分级（首页体重卡胶囊用）
    plan_ok = (
        200 <= s < 300
        and plan_data.get("body_fat") is not None
        and plan_data.get("waist_cm") is not None
        and bool(plan_data.get("body_fat_level"))
    )
    results.append(show("热量预算测算（含体脂/腰围）", s if plan_ok else 500, plan_data))
    results.append(show("体重趋势", *call("GET", "/stats/weight?days=30", token=token)))
    s, body_trend = call("GET", "/stats/body?days=30", token=token)
    # 四条指标齐全 + 身高已填时 BMI 必须算得出来
    bmi_ok = (
        200 <= s < 300
        and len(body_trend.get("metrics", [])) == 4
        and body_trend["metrics"][1]["latest"] is not None
    )
    results.append(show("体型四维趋势（体重/BMI/体脂/腰围）", s if bmi_ok else 500, body_trend))
    results.append(show("本地规则分析", *call("GET", "/stats/analysis?days=30", token=token)))

    # 减肥日历：整月数据（评分 / 状态点 / 月度统计）
    s, cal = call("GET", "/summary/calendar?year=2026&month=9", token=token)
    cal_map = {}
    cal_ok = 200 <= s < 300 and isinstance(cal, dict)
    if cal_ok:
        cal_map = {d["date"]: d for d in cal.get("days", [])}
        cal_ok = (
            len(cal_map) == 30                       # 2026-09 有 30 天
            and today in cal_map
            and cal_map[today]["weight_recorded"]     # 上面记过体重
            and cal["summary"]["record_days"] >= 1
        )
    results.append(show("减肥日历 · 整月数据", s if cal_ok else 500, {
        k: v for k, v in (cal or {}).items() if k != "days"
    } if isinstance(cal, dict) else cal))

    # 减肥日历：每日详情（底部弹层）
    s, day = call("GET", f"/summary/day?date={today}", token=token)
    day_ok = (
        200 <= s < 300
        and day.get("date") == today
        and day.get("status", {}).get("weight_recorded") is True
        and day.get("weight", {}).get("value") is not None
    )
    results.append(show("减肥日历 · 每日详情", s if day_ok else 500, day))

    # 未来日期不能给失败态评分
    s, fut = call("GET", "/summary/day?date=2099-01-01", token=token)
    fut_ok = (
        200 <= s < 300
        and fut.get("is_future") is True
        and fut.get("score") == 0
        and fut.get("level") == "empty"
    )
    results.append(show("减肥日历 · 未来日期不评分", s if fut_ok else 500, fut))

    s, wk = call("GET", "/weekly/report", token=token)
    wm = wk.get("metrics", {}) if isinstance(wk, dict) else {}
    # 体重带体脂/腰围记录过 → 周报必须有值且给出分级
    wk_ok = (
        200 <= s < 300
        and wm.get("body_fat") is not None
        and wm.get("waist_cm") is not None
        and bool(wm.get("body_fat_level"))
        and bool(wm.get("waist_level"))
    )
    results.append(show("周报（含体脂/腰围指标与分级）", s if wk_ok else 500, wk))

    passed = sum(1 for r in results if r)
    total = len(results)
    print(f"\n===== {passed}/{total} 项通过 =====")
    if passed < total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
