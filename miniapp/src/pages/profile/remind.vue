<template>
  <view class="page">
    <!-- ============ 每日固定提醒（主）：写进手机系统日历，不消耗微信订阅次数 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="card-title">每日固定提醒</text>
          <text class="badge">推荐</text>
        </view>
        <text class="state" :class="{ on: systemEnabled && !needsCalendarSync }">{{ systemStateText }}</text>
      </view>
      <text class="desc">每天固定时间提醒记录体重，不需要每天重复授权</text>

      <picker class="picker-row" mode="time" :value="systemTime" @change="onTimeChange">
        <view class="row hit" hover-class="row-hover" role="button" aria-label="修改提醒时间">
          <text class="row-label">提醒时间</text>
          <view class="row-value">
            <text class="row-num">{{ systemTime }}</text>
            <AppIcon name="chevron-right" size="32" />
          </view>
        </view>
      </picker>

      <view
        class="row hit"
        hover-class="row-hover"
        role="switch"
        :aria-checked="systemEnabled"
        aria-label="开启每日提醒"
        @click="onToggleSystem"
      >
        <text class="row-label">开启每日提醒</text>
        <view class="sw" :class="{ on: systemEnabled, disabled: !systemSupported }"><view class="knob" /></view>
      </view>

      <!-- 只保存设置不代表本机有日程；改时后保留提示，并提供恢复入口。 -->
      <view v-if="systemEnabled" class="sync-bar">
        <text class="sync-text">{{ needsCalendarSync
          ? calendarTime ? "提醒时间已修改，请添加新日程并删除旧日程" : "已保存开启设置，请先在手机日历确认日程；缺失时再添加"
          : "没收到提醒？请先在手机日历搜索「记录今日体重」，缺失时可重新添加" }}</text>
        <view class="sync-btn hit" hover-class="sync-btn-hover" role="button" @click="onSyncCalendar">
          <text>{{ busy === "sync" ? "添加中…" : needsCalendarSync ? "添加到日历" : "重新添加" }}</text>
        </view>
      </view>

      <text class="aux">{{ systemSupported
        ? "提醒由手机日历提供，请允许日历通知并开启日程提醒。小程序无法检测日程是否被删除或通知是否被拦截。"
        : "当前设备暂不支持系统每日提醒，你仍可以使用微信智能提醒。" }}</text>
    </view>

    <!-- ============ 微信智能提醒（辅）：当天没记录才发，发送一次消耗一次授权 ============ -->
    <view class="card">
      <view class="card-head head-tap" hover-class="row-hover" role="switch" :aria-checked="wechatEnabled" aria-label="开启微信智能提醒" @click="onToggleWechat">
        <view class="head-l">
          <text class="card-title">微信智能提醒</text>
        </view>
        <view class="sw" :class="{ on: wechatEnabled }"><view class="knob" /></view>
      </view>
      <text class="desc">每天 {{ wechatTime }} 检查，当天未记录体重时通过微信服务通知提醒</text>

      <view class="count-row">
        <text class="count-label">当前状态</text>
        <text class="count-value" :class="{ zero: availableCount === 0 }">{{ countText }}</text>
      </view>

      <view class="renew-btn hit" hover-class="renew-btn-hover" role="button" aria-label="续订下一次提醒" @click="onRenew">
        <text>{{ busy === "renew" ? "请求中…" : "续订下一次提醒" }}</text>
      </view>

      <text class="aux">受微信一次性订阅消息规则限制，每次授权对应一次可用提醒。</text>
    </view>

    <view class="foot">
      <text>日历提醒需要手机日历通知权限；微信提醒仅在当天尚未记录体重且有可用订阅次数时发送。</text>
      <text>两个提醒时间相同时，可能先后收到两条，可将系统提醒时间调早几分钟错开。</text>
    </view>
    <view class="safearea" />
  </view>
</template>

<script setup>
import { ref, computed } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { subscribeApi } from "@/api";
import { useUserStore } from "@/store/user";
import AppIcon from "@/components/AppIcon.vue";
import T from "@/styles/tokens";
import {
  DEFAULT_REMIND_TIME,
  disableDailySystemReminder,
  enableDailySystemReminder,
  isSystemReminderSupported,
  needsSystemCalendarSync,
  renewWechatReminder,
  updateDailySystemReminder,
} from "@/services/reminder";

const user = useUserStore();

// 系统能力：onShow 时实时检测（开发者工具返回不支持不代表真机不支持，真机以 fail 回调为准）
const systemSupported = ref(true);
const systemEnabled = ref(false);
const systemTime = ref(DEFAULT_REMIND_TIME);
const wechatEnabled = ref(false);
const availableCount = ref(0);
const templateId = ref("");
const templateConfigured = ref(true);
const wechatTime = ref("22:05");
// 同一时间只处理一个动作，防连点（"" / "system" / "wechat" / "renew" / "sync"）
const busy = ref("");
// 仅在本机日历 API 成功后保存添加时间；后端开关不能证明本机存在日程。
const calendarTime = ref("");
const needsCalendarSync = computed(() =>
  needsSystemCalendarSync(systemEnabled.value, systemTime.value, calendarTime.value)
);
const systemStateText = computed(() => !systemEnabled.value ? "未开启"
  : needsCalendarSync.value ? calendarTime.value ? "待同步日历" : "待确认日历" : "已添加日历");

// 本地缓存：弱网/冷启动先按上次设置渲染，后端返回后覆盖
const CACHE_KEY = "fit_system_reminder";
const cacheKey = () => user.profile?.id ? `${CACHE_KEY}_${user.profile.id}` : "";

const countText = computed(() =>
  availableCount.value > 0 ? `可用提醒 ${availableCount.value} 次` : "暂无可用提醒次数"
);

function readCache() {
  systemEnabled.value = false;
  systemTime.value = DEFAULT_REMIND_TIME;
  calendarTime.value = "";
  try {
    const key = cacheKey();
    const c = key && uni.getStorageSync(key);
    if (c && typeof c === "object") {
      systemEnabled.value = !!c.enabled;
      if (c.time) systemTime.value = c.time;
      calendarTime.value = c.calendarTime || "";
    }
  } catch (e) {
    /* 缓存读失败按默认值展示 */
  }
}

function writeCache() {
  try {
    const key = cacheKey();
    if (key) uni.setStorageSync(key, {
      enabled: systemEnabled.value, time: systemTime.value, calendarTime: calendarTime.value,
    });
  } catch (e) {
    /* 缓存写失败不影响使用 */
  }
}

/** 用后端返回的权威状态回填页面 */
function applyStatus(st) {
  if (!st) return;
  systemEnabled.value = !!st.system_reminder_enabled;
  systemTime.value = st.system_reminder_time || DEFAULT_REMIND_TIME;
  wechatEnabled.value = !!st.wechat_reminder_enabled;
  availableCount.value = Number(st.available_subscribe_count || 0);
  writeCache();
}

async function load() {
  try {
    await user.ensureLogin();
    if (!busy.value) readCache();
  } catch (e) {
    /* 登录失败时下面的请求会各自报错，页面先按缓存渲染 */
  }
  try {
    const [st, cfg] = await Promise.all([subscribeApi.status(), subscribeApi.config()]);
    applyStatus(st);
    templateId.value = (cfg && cfg.template_id) || "";
    templateConfigured.value = !cfg || cfg.template_configured !== false;
    wechatTime.value = cfg?.remind_time || "22:05";
  } catch (e) {
    console.error("加载提醒设置失败", e);
  }
}

onShow(() => {
  if (busy.value) return;
  systemSupported.value = isSystemReminderSupported();
  readCache();
  load();
});

/** 失败反馈：denied → 引导去设置；unsupported → 提示改用微信提醒；其余给重试提示 */
function handleCalendarFailure(res, action) {
  if (res.reason === "unsupported") {
    uni.showToast({
      title: "当前设备暂不支持系统每日提醒，你仍可以使用微信智能提醒",
      icon: "none",
      duration: 2500,
    });
    return;
  }
  if (res.reason === "denied") {
    uni.showModal({
      title: "需要日历权限",
      content: "请在设置中允许本小程序「写入日历」，然后回来重新开启。",
      confirmText: "去设置",
      success: (r) => {
        if (r.confirm && typeof wx !== "undefined" && wx.openSetting) wx.openSetting({});
      },
    });
    return;
  }
  uni.showToast({ title: `${action}失败，请稍后重试`, icon: "none" });
}

/** 系统提醒开关：开启 → 直接调日历 API（必须在点击手势内先发起） */
function onToggleSystem() {
  if (busy.value) return;
  if (!systemSupported.value) {
    // 不支持也要有明确反馈，其余功能不受影响
    uni.showToast({
      title: "当前设备暂不支持系统每日提醒，你仍可以使用微信智能提醒",
      icon: "none",
      duration: 2500,
    });
    return;
  }
  if (systemEnabled.value) offSystemReminder();
  else onSystemReminder();
}

function onSystemReminder() {
  busy.value = "system";
  // ⚠️ 第一件事就是发起日历调用（点击手势内），拿到结果后再做本地/后端同步
  enableDailySystemReminder(systemTime.value).then(async (res) => {
    if (res.ok) {
      systemEnabled.value = true;
      calendarTime.value = systemTime.value;
      writeCache();
      const saved = await saveSystem({ enabled: true, time: systemTime.value });
      busy.value = "";
      showCalendarConfirmation(saved);
      return;
    }
    busy.value = "";
    handleCalendarFailure(res, "开启");
  });
}

function offSystemReminder() {
  // 微信没有删除手机日历日程的 API：关闭设置 + 明确告知需要手动处理
  uni.showModal({
    title: "关闭每日提醒",
    content: "微信不支持自动删除手机日历里的日程。关闭后，请打开手机日历删除「记录今日体重」，否则系统仍会按原时间提醒。",
    confirmText: "仍要关闭",
    confirmColor: T.danger,
    success: async (r) => {
      if (!r.confirm) return;
      busy.value = "system";
      await disableDailySystemReminder();
      systemEnabled.value = false;
      calendarTime.value = "";
      writeCache();
      const saved = await saveSystem({ enabled: false });
      busy.value = "";
      if (saved) uni.showToast({ title: "已关闭每日提醒", icon: "none" });
    },
  });
}

/** 修改时间只保存设置；按本机添加凭据持续展示待同步状态，退出重进也不会丢失。 */
function onTimeChange(e) {
  if (busy.value) return;
  const val = (e && e.detail && e.detail.value) || "";
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(val) || val === systemTime.value) return;
  systemTime.value = val;
  writeCache();
  busy.value = "system";
  saveSystem({ time: val }).finally(() => { busy.value = ""; });
}

function onSyncCalendar() {
  if (busy.value) return;
  busy.value = "sync";
  // 无法更新/删除旧日程，只能按新时间新增一条；成功后明确提示旧日程需手动删除
  updateDailySystemReminder(systemTime.value).then(async (res) => {
    if (res.ok) {
      calendarTime.value = systemTime.value;
      writeCache();
      const saved = await saveSystem({ enabled: true, time: systemTime.value });
      busy.value = "";
      showCalendarConfirmation(saved);
      return;
    }
    busy.value = "";
    handleCalendarFailure(res, "同步");
  });
}

function showCalendarConfirmation(saved) {
  uni.showModal({
    title: "请确认每日重复提醒",
    content: `已按 ${systemTime.value} 请求添加每天重复日程。请到手机日历检查明天、后天是否都有「记录今日体重」，并确认日程提醒及日历通知已开启。若只有今天，请在日历中编辑重复规则为每天、结束重复为永不；若仍不生效，可在日历中新建每日重复日程。已有旧日程时请先删除，避免重复。${saved ? "" : "小程序设置同步失败，请稍后重试。"}`,
    showCancel: false,
    confirmText: "知道了",
  });
}

/** 同步系统提醒设置到后端（后端只存状态，不操作手机日历） */
async function saveSystem(patch) {
  try {
    const st = await subscribeApi.systemReminder(patch);
    applyStatus(st);
    return true;
  } catch (e) {
    console.error("同步提醒设置失败", e);
    uni.showToast({ title: "设置同步失败，请稍后重试", icon: "none" });
    return false;
  }
}

/** 微信智能提醒开关：只切后端开关，不删除历史授权记录；0 次时不自动关 */
async function onToggleWechat() {
  if (busy.value) return;
  busy.value = "wechat";
  try {
    const st = await subscribeApi.toggle(!wechatEnabled.value);
    applyStatus(st);
    uni.showToast({
      title: wechatEnabled.value ? "已开启微信提醒" : "已关闭微信提醒",
      icon: "none",
    });
  } catch (e) {
    console.error("切换微信提醒失败", e);
  } finally {
    busy.value = "";
  }
}

/** 续订下一次提醒：requestSubscribeMessage 必须由点击直接发起 */
function onRenew() {
  if (busy.value) return;
  const renewal = renewWechatReminder(templateId.value);
  busy.value = "renew";
  renewal.then(async (res) => {
    switch (res.status) {
      case "accept":
        busy.value = "";
        uni.showToast({ title: "已续订下一次提醒", icon: "none" });
        try {
          applyStatus(await subscribeApi.status());
        } catch (e) {
          console.error(e);
        }
        return;
      case "no_template":
        uni.showToast({
          title: templateConfigured.value ? "提醒配置加载中，请稍后再试" : "提醒功能暂未配置模板",
          icon: "none",
        });
        break;
      case "reject":
        uni.showToast({ title: "未授权，无法续订提醒", icon: "none" });
        break;
      case "ban":
        uni.showToast({ title: "订阅已被禁止，可在「设置」中恢复后再试", icon: "none" });
        break;
      case "accept_grant_failed":
        uni.showToast({ title: "授权成功但登记失败，请稍后重试", icon: "none" });
        break;
      case "unsupported":
        uni.showToast({ title: "当前环境不支持微信订阅提醒", icon: "none" });
        break;
      default:
        uni.showToast({ title: "订阅失败，请稍后重试", icon: "none" });
    }
    busy.value = "";
  });
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background: var(--bg);
  padding: var(--gap-card) 0 64rpx;
}

/* ---- 卡片头 ---- */
.badge {
  margin-left: 12rpx;
  padding: 2rpx 14rpx;
  border-radius: var(--r-pill);
  font-size: 20rpx;
  font-weight: 600;
  color: var(--brand-700);
  background: var(--brand-tint);
  flex-shrink: 0;
}
.state {
  flex-shrink: 0;
  font-size: 24rpx;
  color: var(--ink-3);
  &.on {
    color: var(--brand-600);
    font-weight: 600;
  }
}
.desc {
  display: block;
  font-size: 24rpx;
  color: var(--ink-2);
  line-height: 1.6;
}

/* ---- 行 ---- */
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: var(--hit-min);
  margin-top: 8rpx;
  border-top: 1rpx solid var(--line);
  box-sizing: border-box;
}
.row-hover {
  background: var(--color-primary-alpha-0-08);
}
.row-label {
  font-size: 28rpx;
  color: var(--ink);
}
.row-value {
  display: flex;
  align-items: center;
  gap: 4rpx;
}
.row-num {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.picker-row {
  display: block;
}

/* ---- 开关（与「我的」页同款） ---- */
.sw {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  width: 88rpx;
  height: 52rpx;
  border-radius: var(--r-pill);
  background: var(--line-strong);
  padding: 5rpx;
  box-sizing: border-box;
  transition: background 0.25s;
  &.on {
    background: var(--grad-brand);
  }
  &.disabled {
    opacity: 0.55;
  }
  .knob {
    width: 42rpx;
    height: 42rpx;
    border-radius: 50%;
    background: var(--card);
    box-shadow: 0 2rpx 6rpx var(--color-text-alpha-0-15);
    transition: transform 0.25s var(--e-out);
  }
  &.on .knob {
    transform: translateX(36rpx);
  }
}
.head-tap {
  margin-bottom: 16rpx;
}

/* ---- 待同步提示条 ---- */
.sync-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 16rpx;
  padding: 18rpx 24rpx;
  border-radius: var(--r-md);
  background: var(--brand-tint);
}
.sync-text {
  flex: 1;
  font-size: 24rpx;
  color: var(--brand-700);
  line-height: 1.5;
}
.sync-btn {
  flex-shrink: 0;
  padding: 10rpx 28rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  text {
    font-size: 24rpx;
    font-weight: 600;
    color: var(--on-brand);
  }
}
.sync-btn-hover {
  opacity: 0.85;
}

/* ---- 微信智能提醒 ---- */
.count-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: var(--hit-min);
  margin-top: 8rpx;
  border-top: 1rpx solid var(--line);
}
.count-label {
  font-size: 28rpx;
  color: var(--ink);
}
.count-value {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--brand-600);
  &.zero {
    color: var(--ink-3);
    font-weight: 400;
  }
}
.renew-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: var(--hit-min);
  margin-top: 20rpx;
  border-radius: var(--r-md);
  background: var(--grad-brand);
  text {
    font-size: 28rpx;
    font-weight: 600;
    color: var(--on-brand);
  }
}
.renew-btn-hover {
  opacity: 0.88;
}

/* ---- 辅助说明 ---- */
.aux {
  display: block;
  margin-top: 20rpx;
  font-size: 22rpx;
  color: var(--ink-3);
  line-height: 1.6;
}

/* ---- 底部说明 ---- */
.foot {
  margin: 8rpx var(--pad-x) 0;
  text {
    display: block;
    font-size: 22rpx;
    color: var(--ink-3);
    line-height: 1.7;
    text-align: center;
  }
}
.safearea {
  height: env(safe-area-inset-bottom);
}
</style>
