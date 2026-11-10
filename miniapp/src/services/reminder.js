/**
 * 提醒统一模块：手机系统每日提醒 + 微信智能提醒的共用逻辑。
 *
 * 系统每日提醒（主）：微信官方日历能力 wx.addPhoneRepeatCalendar（基础库 2.15.0+，
 * 需 scope.addPhoneCalendar）。两条硬限制必须遵守：
 *   1) 「仅在点击行为时调用」——调用必须发生在用户点击的处理函数里、且是「第一件事」，
 *      不能先 await 网络请求、也不能放进弹窗回调等异步上下文，
 *      否则真机会报 addPhoneRepeatCalendar:fail can only be invoked by user TAP gesture；
 *   2) 微信没有删除/更新手机日历日程的 API——关闭或修改时间时无法定位并移除
 *      已添加的「记录今日体重」重复日程，只能「新增 + 明确引导用户到手机系统日历里手动处理」。
 *
 * 微信智能提醒（辅）：wx.requestSubscribeMessage 一次性订阅（同样要求点击触发），
 * 用户同意后调后端登记一条可用授权（subscribe_grants），发送成功时消耗。
 *
 * 页面不要散落调用 wx.addPhoneRepeatCalendar / wx.requestSubscribeMessage，统一走本模块。
 */
import { subscribeApi } from "@/api";

export const SYSTEM_REMINDER_TITLE = "记录今日体重";
export const SYSTEM_REMINDER_NOTE = "打开「我又轻了」，花几秒记录一下今天的体重。";
export const DEFAULT_REMIND_TIME = "22:00";

// 后端开启仅代表用户意愿，必须在本机按当前时间成功添加过日历。
// 本机凭据也无法证明日程后来没有被手动删除，页面始终保留重新添加入口。
export function needsSystemCalendarSync(enabled, time, calendarTime) {
  return !!enabled && (!calendarTime || calendarTime !== time);
}

/**
 * 运行时能力检测：以函数存在性为准 + canIUse 双重确认。
 * 不做「开发者工具 = 不支持」之类的环境预判——工具里检测失败不代表真机不支持，
 * 真机调用由 fail 回调兜底给出反馈（isSystemReminderSupported 只用于页面展示开关状态）。
 */
export function isSystemReminderSupported() {
  if (typeof wx === "undefined" || typeof wx.addPhoneRepeatCalendar !== "function") {
    return false;
  }
  if (typeof wx.canIUse === "function") {
    try {
      if (!wx.canIUse("addPhoneRepeatCalendar")) return false;
    } catch (e) {
      /* canIUse 异常时以函数存在性为准 */
    }
  }
  return true;
}

/**
 * "HH:MM" → 下一个该时刻的 unix 秒（官方文档单位是「秒」，不是毫秒）。
 * 今天该时刻已过则取明天；非法输入回落到默认 22:00。
 * （导出用于单元测试）
 */
export function nextOccurrenceSeconds(hhmm, now = new Date()) {
  const m = /^([01]?\d|2[0-3]):([0-5]\d)$/.exec(String(hhmm || ""));
  const hour = m ? Number(m[1]) : 22;
  const minute = m ? Number(m[2]) : 0;
  const at = new Date(now.getFullYear(), now.getMonth(), now.getDate(), hour, minute, 0, 0);
  if (at.getTime() <= now.getTime()) at.setDate(at.getDate() + 1);
  return Math.floor(at.getTime() / 1000);
}

/** 日历调用失败原因归类（导出用于单元测试） */
export function classifyCalendarError(errMsg = "") {
  const msg = String(errMsg).toLowerCase();
  if (msg.includes("deny") || msg.includes("denied") || msg.includes("authorize")) {
    return "denied";
  }
  if (
    msg.includes("not support") ||
    msg.includes("unsupported") ||
    msg.includes("not implement")
  ) {
    return "unsupported";
  }
  return "failed";
}

/**
 * 向手机系统日历添加「每天重复」的提醒事件。
 * 必须同步发起：调用方在点击处理函数里第一时间调用本函数。
 */
function addRepeatCalendar(time) {
  return new Promise((resolve) => {
    if (!isSystemReminderSupported()) {
      resolve({ ok: false, reason: "unsupported" });
      return;
    }
    const startTime = nextOccurrenceSeconds(time || DEFAULT_REMIND_TIME);
    wx.addPhoneRepeatCalendar({
      title: SYSTEM_REMINDER_TITLE,
      description: SYSTEM_REMINDER_NOTE,
      startTime,
      // 显式提供非零时长，不依赖客户端默认的 endTime=startTime。
      // 重复结束时间仍不传，按官方定义持续每天重复。
      endTime: String(startTime + 5 * 60),
      allDay: false,
      alarm: true,
      alarmOffset: 0,
      repeatInterval: "day",
      success: () => resolve({ ok: true }),
      fail: (err) => {
        const errMsg = (err && err.errMsg) || "";
        console.warn("addPhoneRepeatCalendar fail:", errMsg);
        resolve({ ok: false, reason: classifyCalendarError(errMsg), errMsg });
      },
    });
  });
}

/** 开启每日系统提醒（必须在点击处理函数首行调用，前面不能有 await） */
export function enableDailySystemReminder(time) {
  return addRepeatCalendar(time);
}

/**
 * 更新时间：微信不支持修改/删除已写入日历的日程，只能按新时间再添加一条。
 * 调用成功后，调用方必须明确提示用户：旧的「记录今日体重」日程需到手机日历中手动删除。
 */
export function updateDailySystemReminder(time) {
  return addRepeatCalendar(time);
}

/**
 * 关闭每日系统提醒。
 * 微信没有任何「删除手机日历日程」的 API，这里只能成功关闭本小程序的设置状态；
 * removed 恒为 false —— 调用方必须向用户说明：需要到手机系统日历里手动删除对应日程。
 */
export function disableDailySystemReminder() {
  return Promise.resolve({ ok: true, removed: false });
}

/**
 * 续订微信智能提醒（一次性订阅）。
 * 必须在点击处理函数首行调用（前面不能有 await / 弹窗），否则会报 TAP gesture 错误。
 * 仅 accept 才向后端登记一条可用授权；reject / ban 均不登记。
 * 返回 status: accept | accept_grant_failed | reject | ban | no_template | unsupported | fail
 */
export function renewWechatReminder(templateId) {
  return new Promise((resolve) => {
    if (!templateId) {
      resolve({ status: "no_template" });
      return;
    }
    if (typeof wx === "undefined" || typeof wx.requestSubscribeMessage !== "function") {
      resolve({ status: "unsupported" });
      return;
    }
    wx.requestSubscribeMessage({
      tmplIds: [templateId],
      success: async (res) => {
        const outcome = (res && res[templateId]) || "reject";
        if (outcome !== "accept") {
          resolve({ status: outcome });
          return;
        }
        try {
          await subscribeApi.grant();
          resolve({ status: "accept" });
        } catch (e) {
          // 授权成功但登记失败：不谎报成功；用户下次点击可重新登记
          console.warn("subscribe grant 登记失败", e);
          resolve({ status: "accept_grant_failed" });
        }
      },
      fail: (err) => resolve({ status: "fail", errMsg: (err && err.errMsg) || "" }),
    });
  });
}
