import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { test } from "node:test";

const source = readFileSync(new URL("../src/services/reminder.js", import.meta.url), "utf8");

/** 以假 wx / 假 subscribeApi 加载模块（import 被剥掉，注入到全局） */
function load(globals = {}) {
  const code = source.replace(/^import .*;$/gm, "");
  return vm.runInNewContext(
    code.replaceAll("export ", "") +
      "\n;({ isSystemReminderSupported, nextOccurrenceSeconds, classifyCalendarError," +
      " enableDailySystemReminder, updateDailySystemReminder, disableDailySystemReminder," +
      " renewWechatReminder, SYSTEM_REMINDER_TITLE, SYSTEM_REMINDER_NOTE, DEFAULT_REMIND_TIME })",
    { console, ...globals }
  );
}

test("nextOccurrenceSeconds 取下一个 HH:MM 的 unix 秒（不是毫秒）", () => {
  const api = load();
  const now = new Date(2026, 9, 16, 21, 0, 0); // 2026-10-16 21:00（本地时区）
  const secs = api.nextOccurrenceSeconds("22:00", now);
  assert.equal(secs, new Date(2026, 9, 16, 22, 0, 0).getTime() / 1000);
  assert.equal(String(secs).length, 10); // 10 位 = 秒；13 位是毫秒，会写错年份

  // 今天已过 → 明天
  assert.equal(api.nextOccurrenceSeconds("20:00", now), new Date(2026, 9, 17, 20, 0, 0).getTime() / 1000);
  // 非法输入回落默认 22:00
  assert.equal(api.nextOccurrenceSeconds("bad", now), new Date(2026, 9, 16, 22, 0, 0).getTime() / 1000);
});

test("isSystemReminderSupported：无 wx / 无 API / canIUse=false 都不支持；canIUse 异常不误判", () => {
  assert.equal(load({}).isSystemReminderSupported(), false);
  assert.equal(load({ wx: {} }).isSystemReminderSupported(), false);
  assert.equal(load({ wx: { addPhoneRepeatCalendar() {} } }).isSystemReminderSupported(), true);
  assert.equal(
    load({ wx: { addPhoneRepeatCalendar() {}, canIUse: () => false } }).isSystemReminderSupported(),
    false
  );
  assert.equal(
    load({
      wx: {
        addPhoneRepeatCalendar() {},
        canIUse: () => {
          throw new Error("boom");
        },
      },
    }).isSystemReminderSupported(),
    true
  );
});

test("enableDailySystemReminder：按官方参数添加「每天重复」事件", async () => {
  const calls = [];
  const api = load({
    wx: {
      addPhoneRepeatCalendar(opts) {
        calls.push(opts);
        opts.success();
      },
      canIUse: () => true,
    },
  });
  const res = await api.enableDailySystemReminder("21:30");
  assert.equal(res.ok, true);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].title, "记录今日体重");
  assert.equal(calls[0].repeatInterval, "day");
  assert.equal(calls[0].alarm, true);
  assert.equal(calls[0].alarmOffset, 0);
  assert.match(calls[0].description, /我又轻了/);
  assert.equal(String(calls[0].startTime).length, 10); // 秒

  // updateDailySystemReminder 等价于再添加一条（微信没有更新/删除能力）
  await api.updateDailySystemReminder("07:05");
  assert.equal(calls.length, 2);
});

test("enableDailySystemReminder：设备不支持时不调用 API，直接给 unsupported", async () => {
  const res = await load({}).enableDailySystemReminder("22:00");
  assert.deepEqual({ ...res }, { ok: false, reason: "unsupported" });
});

test("classifyCalendarError：权限拒绝 / 环境不支持 / 其他失败", () => {
  const api = load();
  assert.equal(api.classifyCalendarError("addPhoneRepeatCalendar:fail authorize denied"), "denied");
  assert.equal(api.classifyCalendarError("fail auth deny"), "denied");
  assert.equal(api.classifyCalendarError("xxx system not support"), "unsupported");
  assert.equal(api.classifyCalendarError("boom"), "failed");
  assert.equal(api.classifyCalendarError(""), "failed");
});

test("enableDailySystemReminder：fail 回调映射 denied 并保留 errMsg", async () => {
  const api = load({
    wx: {
      addPhoneRepeatCalendar: (o) => o.fail({ errMsg: "addPhoneRepeatCalendar:fail deny" }),
      canIUse: () => true,
    },
  });
  const res = await api.enableDailySystemReminder("22:00");
  assert.equal(res.ok, false);
  assert.equal(res.reason, "denied");
  assert.match(res.errMsg, /deny/);
});

test("disableDailySystemReminder：无删除 API，只关闭设置（removed=false）", async () => {
  const res = await load().disableDailySystemReminder();
  assert.equal(res.ok, true);
  assert.equal(res.removed, false);
});

test("renewWechatReminder：accept 才登记授权；reject/ban/fail 不登记", async () => {
  let granted = 0;
  const base = {
    subscribeApi: {
      grant: async () => {
        granted += 1;
      },
    },
  };
  const tmpl = "tmpl_1";

  const accept = load({
    wx: { requestSubscribeMessage: (o) => o.success({ [tmpl]: "accept" }) },
    ...base,
  });
  assert.equal((await accept.renewWechatReminder(tmpl)).status, "accept");
  assert.equal(granted, 1);

  const reject = load({
    wx: { requestSubscribeMessage: (o) => o.success({ [tmpl]: "reject" }) },
    ...base,
  });
  assert.equal((await reject.renewWechatReminder(tmpl)).status, "reject");
  assert.equal(granted, 1);

  const ban = load({
    wx: { requestSubscribeMessage: (o) => o.success({ [tmpl]: "ban" }) },
    ...base,
  });
  assert.equal((await ban.renewWechatReminder(tmpl)).status, "ban");
  assert.equal(granted, 1);

  const failApi = load({
    wx: { requestSubscribeMessage: (o) => o.fail({ errMsg: "fail x" }) },
    ...base,
  });
  assert.equal((await failApi.renewWechatReminder(tmpl)).status, "fail");
  assert.equal(granted, 1);

  // 无模板 / 无 API
  assert.equal((await accept.renewWechatReminder("")).status, "no_template");
  assert.equal((await load({}).renewWechatReminder(tmpl)).status, "unsupported");
});

test("renewWechatReminder：授权成功但登记失败时不谎报 accept", async () => {
  const api = load({
    wx: { requestSubscribeMessage: (o) => o.success({ tmpl_1: "accept" }) },
    subscribeApi: {
      grant: async () => {
        throw new Error("network");
      },
    },
  });
  assert.equal((await api.renewWechatReminder("tmpl_1")).status, "accept_grant_failed");
});
