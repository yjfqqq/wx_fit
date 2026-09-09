<template>
  <page-meta :background-text-style="theme === 'dark' ? 'light' : 'dark'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-top="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-bottom="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :page-style="`background-color:${theme === 'dark' ? '#0E1512' : '#F6F8F7'}`"><navigation-bar title="我的" :front-color="theme === 'dark' ? '#ffffff' : '#000000'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" /></page-meta>
  <view class="page" :class="{ dark: theme === 'dark' }">
    <!-- ============ 顶部个人主页（横向排布，170px 级 → 190rpx 级） ============ -->
    <view class="profile-hero">
      <!-- #ifdef MP-WEIXIN -->
      <!-- 微信官方 chooseAvatar 按钮：点击后弹出系统级头像选择器(含微信头像缩略图 / 相册 / 拍照) -->
      <button
        class="hero-avatar-btn hit"
        open-type="chooseAvatar"
        @chooseavatar="onChooseWechatAvatar"
      >
        <image
          v-if="user.avatarSrc && !avatarBroken"
          class="hero-avatar-img"
          :src="user.avatarSrc"
          mode="aspectFill"
          aria-label="用户头像"
          @error="onAvatarError"
        />
        <view v-else class="hero-avatar hero-avatar-ph" :class="genderClass">
          <text class="hero-avatar-char">{{ user.displayName.slice(0, 1) }}</text>
        </view>
      </button>
      <!-- #endif -->
      <!-- #ifndef MP-WEIXIN -->
      <view class="hero-avatar-wrap hit">
        <image
          v-if="user.avatarSrc && !avatarBroken"
          class="hero-avatar"
          :src="user.avatarSrc"
          mode="aspectFill"
          aria-label="用户头像"
          @error="onAvatarError"
          @click="onAlbumAvatar"
        />
        <view
          v-else
          class="hero-avatar hero-avatar-ph"
          :class="genderClass"
          @click="onAlbumAvatar"
        >
          <text class="hero-avatar-char">{{ user.displayName.slice(0, 1) }}</text>
        </view>
      </view>
      <!-- #endif -->
      <view class="hero-body">
        <view class="hero-name-row" @click="onNicknameTap">
          <template v-if="!editingNickname">
            <text class="hero-name">{{ user.displayName }}</text>
          </template>
          <!-- 微信官方 nickname input：点击后键盘上方自动展示「用微信昵称」快捷填充 -->
          <input
            v-else
            class="hero-name-input"
            type="nickname"
            v-model="nicknameDraft"
            @blur="saveNickname"
            confirm-type="done"
            focus
          />
          <text class="hero-save-chip" v-if="editingNickname" @click.stop="saveNickname">保存</text>
        </view>
        <text class="hero-stat">累计记录 <text class="num hl">{{ overview ? overview.recorded_days : 0 }}</text> 天<text v-if="overview && overview.streak_days"> · 连续 <text class="num">{{ overview.streak_days }}</text> 天</text></text>
      </view>
      <AppIcon name="chevron-right" size="38" />
    </view>

    <view class="grp">目标与测算</view>
    <view class="card menu-list-card">
      <view class="menu" @click="goInfo"><view class="menu-left"><view class="menu-ico profile"><AppIcon name="user-edit" size="38" /></view><view class="menu-txt"><text class="menu-title">个人资料</text><text class="menu-sub">{{ profileSummary }}</text></view></view><text class="status-pill" v-if="!profileDone">去完善</text><AppIcon name="chevron-right" size="36" /></view>
      <view class="menu" @click="goGoal"><view class="menu-left"><view class="menu-ico goal"><AppIcon name="target" size="38" variant="brand" /></view><view class="menu-txt"><text class="menu-title">减重目标</text><text class="menu-sub">{{ goalSummary }}</text></view></view><text class="status-pill">{{ hasGoal ? "进行中" : "去设置" }}</text><AppIcon name="chevron-right" size="36" /></view>
      <view class="menu" @click="goPlan"><view class="menu-left"><view class="menu-ico calorie"><AppIcon name="flame" size="38" variant="amber" /></view><view class="menu-txt"><text class="menu-title">我的热量测算</text><text class="menu-sub">{{ planSub }}</text></view></view><AppIcon name="chevron-right" size="36" /></view>
      <navigator url="/pages/report/report" class="menu"><view class="menu-left"><view class="menu-ico week"><AppIcon name="calendar-stats" size="38" variant="blue" /></view><view class="menu-txt"><text class="menu-title">我的周报</text><text class="menu-sub">每周回顾 · 可保存分享图</text></view></view><AppIcon name="chevron-right" size="36" /></navigator>
    </view>

    <view class="grp">数据与设置</view>
    <view class="card menu-list-card">
      <view class="menu" @click="toggleTheme" role="button" aria-label="浅色和深色主题切换"><view class="menu-left"><view class="menu-ico theme"><AppIcon name="star" size="38" /></view><view class="menu-txt"><text class="menu-title">主题模式</text><text class="menu-sub">{{ themeText }}</text></view></view><view class="menu-right"><view class="switch" :class="{ on: theme === 'dark' }" role="switch" :aria-checked="theme === 'dark'"><view class="knob" /></view></view></view>
      <view class="menu" role="group" aria-label="体重单位切换"><view class="menu-left"><view class="menu-ico data"><AppIcon name="scale" size="38" variant="brand" /></view><view class="menu-txt"><text class="menu-title">体重单位</text><text class="menu-sub">体重输入和展示统一使用{{ weightUnitLabel }}</text></view></view><view class="unit-switch"><view class="unit-option" :class="{ on: weightUnit === WEIGHT_UNIT_JIN }" role="radio" :aria-checked="weightUnit === WEIGHT_UNIT_JIN" @click.stop="changeWeightUnit(WEIGHT_UNIT_JIN)">斤</view><view class="unit-option" :class="{ on: weightUnit === WEIGHT_UNIT_KG }" role="radio" :aria-checked="weightUnit === WEIGHT_UNIT_KG" @click.stop="changeWeightUnit(WEIGHT_UNIT_KG)">公斤</view></view></view>
      <!-- 「我的健康档案」暂未实现，提审前先隐藏：审核员遍历页面看到「即将上线」会判功能不完整 -->
      <view class="menu" @click="exportCsv"><view class="menu-left"><view class="menu-ico data"><AppIcon name="database-export" size="38" variant="blue" /></view><view class="menu-txt"><text class="menu-title">导出数据（CSV）</text><text class="menu-sub">把记录带走，随时可查</text></view></view><AppIcon name="chevron-right" size="36" /></view>
      <view class="menu" @click="onRemind" role="button" aria-label="每日记录提醒开关"><view class="menu-left"><view class="menu-ico bell"><AppIcon name="bell" size="38" variant="brand" /></view><view class="menu-txt"><text class="menu-title">每日记录提醒</text><text class="menu-sub" :class="{ on: remind.enabled }">{{ remindText }}</text></view></view><view class="menu-right"><view class="switch" :class="{ on: remind.enabled }" role="switch" :aria-checked="remind.enabled"><view class="knob" /></view></view></view>
      <view class="menu" @click="showHelp"><view class="menu-left"><view class="menu-ico help"><AppIcon name="help-circle" size="38" /></view><view class="menu-txt"><text class="menu-title">使用帮助</text><text class="menu-sub">记录和目标设置说明</text></view></view><AppIcon name="chevron-right" size="36" /></view>
      <view class="menu clear-data" :class="{ disabled: clearingData }" @click="confirmClearData" role="button" :aria-disabled="clearingData"><view class="menu-left"><view class="menu-ico clear"><AppIcon name="alert-circle" size="38" variant="amber" /></view><view class="menu-txt"><text class="menu-title danger">清除数据</text><text class="menu-sub">删除全部体重、饮食、运动和步数记录</text></view></view><text class="clear-status" v-if="clearingData">清除中…</text><AppIcon v-else name="chevron-right" size="36" /></view>
    </view>

    <view class="disclaimer">本工具仅用于个人数据记录,不构成医疗建议</view>

    <!-- ICP 备案号：微信要求小程序内必须展示；点击整行可复制后到工信部网站核验 -->
    <view class="icp" @click="copyIcp" role="button" aria-label="复制备案号">
      <text class="icp-num">{{ ICP_NUMBER }}</text>
    </view>
    <view class="safearea" />
  </view>
</template>

<script setup>
import { ref, computed } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { authApi, recordApi, statsApi, subscribeApi } from "@/api";
import { BASE_URL } from "@/api/request";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import { theme, setTheme, applyTheme } from "@/utils/theme";
import {
  WEIGHT_UNIT_JIN,
  WEIGHT_UNIT_KG,
  formatWeight,
  setWeightUnit,
  weightUnit,
  weightUnitLabel,
} from "@/utils/weight-unit";
import { pauseWerunAutoSync } from "@/utils/werun";
import { ICP_NUMBER, ICP_QUERY_URL } from "@/config";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const todayStr = today(); // 本地时区的今天（toISOString 是 UTC，凌晨会差一天）

const activityLabels = ["久坐少动", "轻度活动", "中度活动", "高活动量", "运动员级"];

const form = ref({ gender: 1, birthday: "", height_cm: "", activity_level: 1 });
const goal = ref(null);
const plan = ref(null);
const overview = ref(null);
// 昵称就地编辑：点 hero-name-row 切换到 input，失焦或点保存 chip 提交
const editingNickname = ref(false);
const nicknameDraft = ref("");
const nicknameSaving = ref(false);
// 头像就地编辑保存中的标志
const avatarSaving = ref(false);
const remind = ref({ enabled: false, remind_time: "22:00", template_id: "" });
// 防抖：requestSubscribeMessage 弹窗期间/接口往返期间忽略重复点击
// （连点会报 requestSubscribeMessage:fail last call has not ended）
const remindBusy = ref(false);
// 清除接口执行期间锁定入口，避免连续点击发出重复删除请求
const clearingData = ref(false);
// 头像加载失败时置 true，退回首字占位图，避免留一片空白
const avatarBroken = ref(false);

const hasGoal = computed(() => !!(goal.value && goal.value.target_weight));
const goalSummary = computed(() =>
  hasGoal.value
    ? `${formatWeight(goal.value.start_weight)} 至 ${formatWeight(goal.value.target_weight)} ${weightUnitLabel.value}`
    : "设置你的目标体重"
);
const genderClass = computed(() => (form.value.gender === 2 ? "girl" : "boy"));
const remindText = computed(() =>
  remind.value.enabled
    ? `已开启 · 每天 ${remind.value.remind_time}`
    : "未开启"
);
const themeText = computed(() =>
  theme.value === "dark" ? "深色模式 · 减少夜间亮度" : "浅色模式 · 清爽明亮"
);
// 「个人资料」菜单项摘要：性别 · 年龄 · 身高 · 活动量
const profileDone = computed(() => !!(form.value.gender && form.value.height_cm));
const profileSummary = computed(() => {
  const f = form.value;
  const parts = [];
  parts.push(f.gender === 2 ? "女" : f.gender === 1 ? "男" : "未填性别");
  if (f.birthday) {
    const b = new Date(f.birthday);
    const t = new Date();
    let age = t.getFullYear() - b.getFullYear();
    if (t.getMonth() + 1 < b.getMonth() + 1 || (t.getMonth() + 1 === b.getMonth() + 1 && t.getDate() < b.getDate())) age--;
    parts.push(Math.max(age, 0) + "岁");
  }
  if (f.height_cm) parts.push(f.height_cm + "cm");
  parts.push(activityLabels[f.activity_level - 1] || activityLabels[0]);
  return parts.join(" · ");
});
// 资料不全时 plan.bmr 为 null，直接用 Math.round 会抛错，这里统一兜底
const planSub = computed(() => {
  const p = plan.value;
  if (!p || p.bmr == null || p.tdee == null) return "补全资料后自动测算每日预算";
  return `BMR ${Math.round(p.bmr)} · TDEE ${Math.round(p.tdee)} 千卡`;
});
const lostText = computed(() => {
  const v = overview.value?.total_lost;
  return v == null ? "--" : Number(v).toFixed(1);
});

// 微信 chooseAvatar 回调：用户从官方面板选了头像（含微信头像 / 相册 / 拍照），立即上传保存
function onChooseWechatAvatar(e) {
  if (e.detail && e.detail.avatarUrl) saveAvatar(e.detail.avatarUrl);
}
// 非 MP-WEIXIN 平台没有 chooseAvatar，提供简单的相册选择
function onAlbumAvatar() {
  if (typeof uni.chooseMedia === "function") {
    uni.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      sizeType: ["compressed"],
      success: (res) => {
        const f = res.tempFiles && res.tempFiles[0];
        if (f && (f.tempFilePath || f.path)) saveAvatar(f.tempFilePath || f.path);
      },
    });
    return;
  }
  uni.chooseImage({
    count: 1,
    sizeType: ["compressed"],
    sourceType: ["album", "camera"],
    success: (r) => saveAvatar(r.tempFilePaths && r.tempFilePaths[0]),
  });
}
// 云托管 callContainer 文本请求体上限 100KiB，base64 留足余量
const MAX_AVATAR_B64 = 90 * 1024;

function getFs() {
  if (typeof uni !== "undefined" && uni.getFileSystemManager) {
    return uni.getFileSystemManager();
  }
  if (typeof wx !== "undefined" && wx.getFileSystemManager) {
    return wx.getFileSystemManager();
  }
  return null;
}

/** 读成 base64 字符串（不经网络，纯本地文件读取） */
function readFileBase64(filePath) {
  return new Promise((resolve, reject) => {
    const fs = getFs();
    if (!fs) {
      reject(new Error("当前环境不支持读取文件"));
      return;
    }
    fs.readFile({
      filePath,
      encoding: "base64",
      success: (r) => resolve(r.data || ""),
      fail: reject,
    });
  });
}

/** 尺寸压缩；失败/不支持时原样返回，交由下一级兜底 */
function compressImage(src, width) {
  return new Promise((resolve) => {
    if (typeof wx !== "undefined" && wx.compressImage) {
      wx.compressImage({
        src,
        compressedWidth: width,
        quality: 70,
        success: (r) => resolve(r.tempFilePath || src),
        fail: () => resolve(src),
      });
    } else {
      resolve(src);
    }
  });
}

/** 头像 → base64：原图够小直接用，否则按 300px / 200px 逐级压缩 */
async function avatarToBase64(src) {
  let b64 = await readFileBase64(src);
  if (b64.length <= MAX_AVATAR_B64) return b64;
  for (const w of [300, 200]) {
    b64 = await readFileBase64(await compressImage(src, w));
    if (b64.length <= MAX_AVATAR_B64) return b64;
  }
  throw new Error("头像过大，请换一张图片");
}

async function saveAvatar(tempPath) {
  if (!tempPath) return;
  if (avatarSaving.value) return;
  avatarSaving.value = true;
  try {
    await user.ensureLogin();
    const base64 = await avatarToBase64(tempPath);
    const profile = await authApi.uploadAvatar(base64);
    user.resetAvatarLocal();
    if (profile) user.profile = profile;
    await user.loadAvatarData();
    avatarBroken.value = false;
    uni.showToast({ title: "头像已更新", icon: "success" });
  } catch (e) {
    console.error(e);
    const msg = e && e.message;
    uni.showToast({
      title: msg && /头像|图片|文件/.test(msg) ? msg : "头像更新失败",
      icon: "none",
      duration: 2500,
    });
  } finally {
    avatarSaving.value = false;
  }
}
// 点昵称 → 就地切换成输入框
function onNicknameTap() {
  if (editingNickname.value) return;
  nicknameDraft.value = user.profile?.nickname || "";
  editingNickname.value = true;
}
async function saveNickname() {
  // 失焦触发，draft 已更新；防重复：若不在编辑态直接返回
  if (!editingNickname.value) return;
  const nick = nicknameDraft.value.trim();
  if (!nick) {
    editingNickname.value = false;
    uni.showToast({ title: "昵称不能为空", icon: "none" });
    return;
  }
  if (nick === (user.profile?.nickname || "")) {
    editingNickname.value = false;
    return;
  }
  nicknameSaving.value = true;
  try {
    await user.ensureLogin();
    const profile = await user.saveProfile({ nickname: nick });
    if (profile) user.profile = profile;
    editingNickname.value = false;
    uni.showToast({ title: "昵称已更新", icon: "success" });
  } catch (e) {
    console.error(e);
    uni.showToast({ title: "昵称保存失败", icon: "none" });
  } finally {
    nicknameSaving.value = false;
  }
}

function onAvatarError() {
  // 本地临时路径 + 网络地址都加载失败时，退回首字占位图，避免留一片空白
  avatarBroken.value = true;
}

function goGoal() {
  uni.navigateTo({ url: "/pages/profile/goal" });
}
function goInfo() {
  uni.navigateTo({ url: "/pages/profile/info" });
}
function goPlan() {
  uni.navigateTo({ url: "/pages/profile/plan" });
}
function changeWeightUnit(unit) {
  if (weightUnit.value === unit) return;
  setWeightUnit(unit);
  uni.showToast({ title: `已切换为${weightUnitLabel.value}`, icon: "none" });
}
function goCustom() {
  uni.navigateTo({ url: "/pages/record/food-custom" });
}
// 提审前已隐藏「我的健康档案」入口（占位功能会被判不完整）。
// 功能做完时：把 template 里菜单项的注释解开、恢复 @click="showHealthTip" 即可。
function showHealthTip() {
  uni.showToast({ title: "健康档案功能即将上线", icon: "none" });
}
function showHelp() {
  uni.showModal({
    title: "使用帮助",
    content: "每天记录体重和饮食，系统会根据你的目标生成热量预算与趋势数据。",
    showCancel: false,
  });
}

function showConfirm(options) {
  return new Promise((resolve) => {
    uni.showModal({
      ...options,
      success: (result) => resolve(!!result.confirm),
      fail: () => resolve(false),
    });
  });
}

async function confirmClearData() {
  if (clearingData.value) return;

  const continueDelete = await showConfirm({
    title: "清除全部记录",
    content: "将删除你的体重、饮食、运动和步数记录。账号、个人资料和减重目标会保留，微信步数以后可手动重新同步。",
    confirmText: "继续",
    cancelText: "取消",
    confirmColor: "#D04538",
  });
  if (!continueDelete) return;

  const confirmed = await showConfirm({
    title: "再次确认删除",
    content: "所有记录删除后无法恢复，确定要继续吗？",
    confirmText: "确定删除",
    cancelText: "我再想想",
    confirmColor: "#D04538",
  });
  if (!confirmed) return;

  clearingData.value = true;
  uni.showLoading({ title: "正在清除", mask: true });
  let toastOptions = null;
  try {
    await user.ensureLogin();
    await recordApi.clearAll();
    pauseWerunAutoSync();

    // 先立即清空页面数字，再请求一次最新统计，避免接口成功后仍短暂显示旧记录。
    overview.value = null;
    try {
      const [nextOverview, nextPlan] = await Promise.all([
        statsApi.overview(),
        statsApi.plan(),
      ]);
      overview.value = nextOverview;
      plan.value = nextPlan;
    } catch (refreshError) {
      console.error("清除后刷新统计失败", refreshError);
    }
    toastOptions = { title: "记录已全部清除", icon: "success" };
  } catch (error) {
    console.error(error);
    toastOptions = { title: "清除失败，请稍后重试", icon: "none" };
  } finally {
    uni.hideLoading();
    clearingData.value = false;
  }
  if (toastOptions) uni.showToast(toastOptions);
}

function exportCsv() {
  const root = BASE_URL.replace(/\/api\/v1\/?$/, "");
  uni.showLoading({ title: "导出中" });
  uni.downloadFile({
    url: `${root}/api/v1/export/records.csv?days=365`,
    header: { Authorization: `Bearer ${uni.getStorageSync("token")}` },
    success: (res) => {
      if (res.statusCode === 200) {
        uni.openDocument({
          filePath: res.tempFilePath,
          showMenu: true,
          fail: () => uni.showToast({ title: "当前环境无法预览文件", icon: "none" }),
        });
      } else {
        uni.showToast({ title: "导出失败", icon: "none" });
      }
    },
    fail: () => uni.showToast({ title: "网络错误", icon: "none" }),
    complete: () => uni.hideLoading(),
  });
}
// 每日打卡提醒：开启 = 申请一次性订阅授权 → 上报 grant → 打开开关
// 注意 requestSubscribeMessage 必须在用户点击回调里同步调用（不能先 await），
// 所以模板 ID 在页面加载时就预取好了
function onRemind() {
  if (remindBusy.value) return;
  if (!remind.value.template_id) {
    // template_configured=false = 服务端确实没配模板；否则多半是配置还没加载完
    uni.showToast({
      title:
        remind.value.template_configured === false
          ? "提醒功能暂未配置模板"
          : "提醒配置加载中，请稍后再试",
      icon: "none",
    });
    return;
  }
  if (remind.value.enabled) {
    uni.showModal({
      title: "关闭提醒",
      content: `不再发送每天 ${remind.value.remind_time} 的打卡提醒？`,
      success: async (r) => {
        if (r.confirm) {
          remindBusy.value = true;
          try {
            // toggle 接口不返回 template_id，保留本地已预取的值，否则下次点击会误判"未配置模板"
            remind.value = { ...remind.value, ...(await subscribeApi.toggle(false)) };
            uni.showToast({ title: "已关闭", icon: "none" });
          } finally {
            remindBusy.value = false;
          }
        }
      },
    });
    return;
  }
  remindBusy.value = true;
  uni.requestSubscribeMessage({
    tmplIds: [remind.value.template_id],
    success: async (res) => {
      // 拒绝授权：既不存 grant 也不开开关，否则开关开着却永远 no_grant 收不到
      if (res[remind.value.template_id] !== "accept") {
        uni.showToast({ title: "未授权将无法收到提醒", icon: "none" });
        remindBusy.value = false;
        return;
      }
      try {
        await subscribeApi.grant();
      } catch (e) {
        console.error(e);
      }
      try {
        remind.value = { ...remind.value, ...(await subscribeApi.toggle(true)) };
        uni.showToast({ title: "已开启", icon: "success" });
      } finally {
        remindBusy.value = false;
      }
    },
    fail: (err) => {
      // 订阅授权失败的 errMsg 是定位关键（主开关关闭 / 模板 ID 无效 / 非点击触发等）
      console.error("requestSubscribeMessage fail:", err);
      uni.showModal({
        title: "订阅授权失败",
        content: (err && err.errMsg) || "未知错误",
        showCancel: false,
      });
      remindBusy.value = false;
    },
  });
}

async function load() {
  try {
    await user.ensureLogin();
    // 每次进页强制刷新微信资料（昵称/头像可能在授权页被改过）
    await user.loadProfile();
    // 头像经 callContainer 取 base64 data URI（不走公网域名，无需白名单）
    avatarBroken.value = false;
    await user.loadAvatarData();
    const p = user.profile;
    if (p) {
      form.value = {
        gender: p.gender || 1,
        birthday: p.birthday || "",
        height_cm: p.height_cm ? String(p.height_cm) : "",
        activity_level: p.activity_level || 1,
      };
    }
    const [g, pl, ov] = await Promise.all([
      authApi.getGoal(),
      statsApi.plan(),
      statsApi.overview(),
    ]);
    goal.value = g;
    plan.value = pl;
    overview.value = ov;

    // 打卡提醒状态 + 模板 ID（供点击时同步调用 requestSubscribeMessage）
    try {
      const [st, cfg] = await Promise.all([
        subscribeApi.status(),
        subscribeApi.config(),
      ]);
      remind.value = { ...st, template_id: cfg.template_id || "" };
    } catch (e) {
      console.error(e);
    }
  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  load();
  applyTheme(); // 进入本页时同步深色类（导航回来也保持）
});

function toggleTheme() {
  setTheme(theme.value === "dark" ? "light" : "dark");
}

/**
 * 复制备案号到剪贴板
 * 小程序 web-view 只能加载自己业务域名下的页面，无法内联跳转工信部站点，
 * 所以用「复制备案号 + 提示查询入口」的方式满足备案号可核验的要求。
 */
function copyIcp() {
  uni.setClipboardData({
    data: ICP_NUMBER,
    success: () => {
      // setClipboardData 自带 toast，这里只补一条查询入口提示
      uni.showModal({
        title: "备案号已复制",
        content: `可到工信部备案查询系统核验：${ICP_QUERY_URL}`,
        confirmText: "知道了",
        showCancel: false,
      });
    },
    fail: () => uni.showToast({ title: "复制失败", icon: "none" }),
  });
}
</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  padding: 24rpx 0 64rpx;
  background: var(--bg);
  box-sizing: border-box;
}

/* ============ 顶部个人主页（横向，压缩头部高度） ============ */
.profile-hero {
  display: flex;
  align-items: center;
  gap: 24rpx;
  padding: 32rpx;
  margin: var(--gap-card) var(--pad-x) 0;
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-card);
}
.hero-avatar {
  width: 128rpx;
  height: 128rpx;
  border-radius: 50%;
  background: var(--card);
  border: 6rpx solid var(--card);
  box-shadow: 0 8rpx 24rpx rgba(6, 121, 76, 0.20);
  flex-shrink: 0;
}
/* MP-WEIXIN 下：把头像包在 chooseAvatar 按钮里（按钮透明，保留系统面板能力） */
.hero-avatar-btn {
  margin: 0;
  padding: 0;
  border-radius: 50%;
  line-height: 1;
  background: transparent;
  border: none;
  overflow: visible;
  flex-shrink: 0;
}
button.hero-avatar-btn::after { display: none; }
.hero-avatar-img {
  width: 128rpx;
  height: 128rpx;
  border-radius: 50%;
  background: var(--card);
  border: 6rpx solid var(--card);
  box-shadow: 0 8rpx 24rpx rgba(6, 121, 76, 0.20);
  display: block;
}
.hero-avatar-wrap {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}
.hero-avatar-ph {
  display: flex;
  align-items: center;
  justify-content: center;
  &.boy {
    background: var(--grad-brand);
  }
  &.girl {
    background: var(--grad-blue);
  }
  .hero-avatar-char {
    font-size: 56rpx;
    font-weight: 700;
    color: var(--on-brand);
  }
}
.hero-body {
  flex: 1;
  min-width: 0;
}
.hero-name-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.hero-name {
  font-size: 36rpx;
  font-weight: 700;
  color: var(--ink);
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.2;
  letter-spacing: -0.4rpx;
}
.hero-stat {
  display: block;
  margin-top: 6rpx;
  font-size: 23rpx;
  color: var(--ink-3);
  font-variant-numeric: tabular-nums;
  .hl { color: var(--brand); font-weight: 700; }
  .num { font-variant-numeric: tabular-nums; }
}
/* 分组标题 */
.grp {
  font-size: 23rpx;
  font-weight: 700;
  color: var(--ink-3);
  letter-spacing: 0.6rpx;
  padding: 32rpx 32rpx 16rpx;
}

/* 底部安全区：避免 iPhone 横条压住最后一项 */
.safearea {
  height: 24rpx;
}

/* 昵称就地编辑：input 形态 + 行内"保存"chip */
.hero-name-input {
  font-size: 42rpx;
  font-weight: 700;
  color: var(--ink);
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: 12rpx;
  padding: 6rpx 16rpx;
  width: 320rpx;
  text-align: center;
  height: 56rpx;
  line-height: 56rpx;
}
.hero-save-chip {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--on-brand);
  background: var(--grad-brand);
  padding: 8rpx 24rpx;
  border-radius: var(--r-pill);
  margin-left: 12rpx;
  flex-shrink: 0;
  box-shadow: var(--shadow-btn);
}

/* 个人资料入口卡片(只包一个菜单项,保持清爽) */
.menu-card {
  padding: 12rpx 32rpx;
}
.menu-list-card {
  padding: 0 32rpx;
  overflow: hidden;
}
/* ============ 卡片 ============ */
.card {
  background: var(--card);
  border-radius: var(--r-lg);
  padding: var(--pad-card);
  margin: var(--gap-card) var(--pad-x) 0;
  box-shadow: var(--shadow-card);
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32rpx;
}
.head-l {
  display: flex;
  align-items: center;
}
.head-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  margin-right: 12rpx;
  &.c-green {
    background: var(--brand);
  }
  &.c-amber {
    background: var(--amber);
  }
  &.c-blue {
    background: var(--blue);
  }
}
.card-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
}

/* ============ 表单 ============ */
.field {
  margin-bottom: 24rpx;
}
.field-row {
  display: flex;
  gap: 24rpx;
}
.flex1 {
  flex: 1;
  min-width: 0;
}
.label {
  display: block;
  font-size: 24rpx;
  font-weight: 500;
  color: var(--ink-2);
  margin-bottom: 12rpx;
}
.seg {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 8rpx;
}
.seg-item {
  flex: 1;
  text-align: center;
  padding: 20rpx 0;
  border-radius: var(--r-pill);
  font-size: 28rpx;
  color: var(--ink-3);
  transition: all 0.2s;
  &.on {
    background: var(--card);
    color: var(--brand-deep);
    font-weight: 600;
    box-shadow: var(--shadow-card);
  }
}
.picker {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 88rpx;
  background: var(--surface-2);
  border: 1rpx solid var(--line);
  border-radius: var(--r-md);
  padding: 0 24rpx;
  font-size: 30rpx;
  color: var(--ink);
  box-sizing: border-box;
  &.empty {
    color: var(--ink-3);
  }
}
.chev-r {
  color: var(--ink-3);
  font-size: 32rpx;
}
.input-wrap {
  position: relative;
}
.input {
  height: 88rpx;
  width: 100%;
  background: var(--surface-2);
  border: 1rpx solid var(--line);
  border-radius: var(--r-md);
  padding: 0 24rpx;
  font-size: 30rpx;
  color: var(--ink);
  box-sizing: border-box;
}
.unit-suffix {
  position: absolute;
  right: 24rpx;
  top: 50%;
  transform: translateY(-50%);
  font-size: 26rpx;
  color: var(--ink-3);
  font-weight: 500;
}
.btn {
  width: 100%;
  height: 96rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 32rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 12rpx;
  box-shadow: var(--shadow-btn);
}
button.btn {
  line-height: 96rpx;
}

/* ============ 目标 ============ */
.link-chip {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--brand-deep);
  background: var(--brand-tint);
  padding: 8rpx 24rpx;
  border-radius: var(--r-pill);
}
.goal-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8rpx 0;
}
.goal-item {
  flex: 1;
  text-align: center;
}
.goal-circle {
  width: 128rpx;
  height: 128rpx;
  border-radius: 50%;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  &.start {
    background: var(--amber-tint);
    border: 6rpx solid var(--amber-fill);
  }
  &.target {
    background: var(--brand-tint);
    border: 6rpx solid var(--brand);
  }
  .gv {
    font-size: 40rpx;
    font-weight: 700;
    color: var(--ink);
  }
}
.gl {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 12rpx;
}
.goal-flow {
  flex: 0 0 190rpx;
  text-align: center;
  .flow-tag {
    display: inline-block;
    margin-top: 8rpx;
    font-size: 22rpx;
    color: var(--brand-deep);
    background: var(--brand-tint);
    padding: 6rpx 16rpx;
    border-radius: var(--r-pill);
    font-weight: 600;
  }
  .ft-unit {
    font-weight: 400;
  }
}
.empty-goal {
  text-align: center;
  padding: 20rpx 0 8rpx;
  .eg-main {
    display: block;
    font-size: 28rpx;
    font-weight: 500;
    color: var(--ink-2);
  }
  .eg-sub {
    display: block;
    font-size: 22rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
  .eg-btn {
    display: inline-block;
    margin-top: 24rpx;
    font-size: 26rpx;
    font-weight: 500;
    color: var(--on-brand);
    background: var(--grad-brand);
    padding: 16rpx 48rpx;
    border-radius: var(--r-pill);
    box-shadow: var(--shadow-btn);
  }
}

/* ============ 测算 ============ */
.plan-grid {
  display: flex;
  align-items: stretch;
}
.plan-item {
  flex: 1;
  text-align: center;
  display: flex;
  flex-direction: column;
  justify-content: center;
  .pv {
    font-size: 40rpx;
    font-weight: 700;
    color: var(--ink);
  }
  .pl {
    font-size: 20rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
  &.hl {
    background: var(--brand-tint);
    border-radius: var(--r-md);
    padding: 20rpx 8rpx;
    .pv {
      color: var(--brand-deep);
    }
    .pl {
      color: var(--brand-deep);
      font-weight: 500;
    }
  }
}
.plan-sep {
  width: 1rpx;
  margin: 8rpx 20rpx;
  background: var(--line);
}
.plan-note {
  display: flex;
  align-items: flex-start;
  margin-top: 24rpx;
  background: var(--surface-2);
  border-radius: var(--r-sm);
  padding: 16rpx 20rpx;
  font-size: 22rpx;
  color: var(--ink-3);
  line-height: 1.6;
  .note-ico {
    margin-right: 8rpx;
  }
}

/* ============ 概览 ============ */
.stat-grid {
  display: flex;
}
.stat {
  flex: 1;
  text-align: center;
  .sv {
    display: block;
    font-size: 44rpx;
    font-weight: 700;
    color: var(--ink);
    &.hl {
      color: var(--brand-deep);
    }
  }
  .sl {
    display: block;
    font-size: 20rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
}

/* ============ 菜单 ============ */
.menu {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20rpx 0;
  &:not(:last-child) {
    border-bottom: 1rpx solid var(--line);
  }
}
.menu-left {
  display: flex;
  align-items: center;
  flex: 1;
}
.menu-ico {
  width: 68rpx;
  height: 68rpx;
  border-radius: 20rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20rpx;
  flex-shrink: 0;
  &.bell { background: var(--brand-tint); }
  &.food {
    background: var(--brand-tint);
  }
  &.data {
    background: var(--blue-tint);
  }
  &.profile {
    background: var(--surface-2);
  }
  &.goal { background: var(--brand-tint); }
  &.calorie { background: var(--amber-tint); }
  &.week { background: var(--blue-tint); }
  &.health { background: var(--blue-tint); }
  &.theme { background: var(--surface-2); }
  &.help { background: var(--surface-2); }
  &.clear { background: var(--red-tint); }
}
.menu-txt {
  flex: 1;
}
.menu-title {
  display: block;
  font-size: 28rpx;
  color: var(--ink);
}
.menu-sub {
  display: block;
  font-size: 20rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
  &.on {
    color: var(--brand-deep);
  }
}
.menu-title.danger {
  color: var(--red);
  font-weight: 600;
}
.clear-data.disabled {
  opacity: 0.55;
  pointer-events: none;
}
.clear-status {
  flex-shrink: 0;
  color: var(--red);
  font-size: 22rpx;
}
.menu-right {
  .switch {
    flex-shrink: 0; /* 防 flex 行挤压变窄，圆圈按固定位移滑动会溢出轨道 */
    display: flex; /* knob 垂直居中靠 flex，不依赖 rpx 像素对齐 */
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
    .knob {
      width: 42rpx;
      height: 42rpx;
      border-radius: 50%;
      background: var(--card);
      box-shadow: 0 2rpx 6rpx rgba(0, 0, 0, 0.15);
      transition: transform 0.25s var(--e-out);
    }
    /* 位移 = 88 - 5*2(内边距) - 42(圆圈) = 36rpx，刚好贴右内边 */
    &.on .knob {
      transform: translateX(36rpx);
    }
  }
}
.unit-switch {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 5rpx;
  margin-left: 16rpx;
  border-radius: var(--r-pill);
  background: var(--surface-2);
  border: 1rpx solid var(--line);
}
.unit-option {
  min-width: 64rpx;
  height: 44rpx;
  padding: 0 10rpx;
  box-sizing: border-box;
  border-radius: var(--r-pill);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--ink-3);
  font-size: 22rpx;
  transition: color 0.2s, background 0.2s;
  &.on {
    color: var(--on-brand);
    background: var(--brand);
    font-weight: 600;
  }
}
.status-pill {
  flex-shrink: 0;
  color: var(--brand);
  background: var(--brand-tint);
  font-size: 21rpx;
  font-weight: 700;
  padding: 6rpx 14rpx;
  border-radius: var(--r-pill);
}
.card-hint {
  display: block;
  font-size: 20rpx;
  color: var(--ink-3);
  margin-top: 12rpx;
  line-height: 1.6;
  background: var(--surface-2);
  border-radius: var(--r-sm);
  padding: 16rpx 20rpx;
}

.disclaimer {
  margin: 24rpx var(--pad-x) 0;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}

/* ICP 备案号：居中一行 */
.icp {
  margin: 16rpx var(--pad-x) 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.icp-num {
  font-size: 20rpx;
  color: var(--ink-3);
  font-variant-numeric: tabular-nums;
}
</style>
