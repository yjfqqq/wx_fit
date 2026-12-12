<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="我的" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- ============ 顶部个人主页卡（头像昵称 + 成就概览三栏） ============ -->
    <view class="card-panel profile-hero">
      <view class="hero-glow" />
      <view class="hero-top">
        <!-- 微信官方 chooseAvatar 按钮：点击弹出系统头像选择器 -->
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
          <view class="avatar-cam-dot">
            <AppIcon name="camera" size="20" color="#FFFFFF" />
          </view>
        </button>

        <view class="hero-body" @click="openHeroSheet">
          <text class="hero-name">{{ user.displayName }}</text>
          <text class="hero-sub">{{ profileDone ? profileSummary : "点击设置头像、昵称与个人资料" }}</text>
        </view>

        <view class="hero-edit-pill hit" hover-class="pill-hover" @click.stop="openHeroSheet" aria-label="编辑头像或昵称" role="button">
          <AppIcon name="edit" size="24" color="var(--brand-700)" />
          <text>编辑</text>
        </view>
      </view>

      <!-- 个人成就三栏数据条 -->
      <view class="hero-metrics">
        <view class="hm-item">
          <view class="hm-val-row">
            <text class="hm-val num hl">{{ overview ? overview.recorded_days : 0 }}</text>
            <text class="hm-unit">天</text>
          </view>
          <text class="hm-label">累计记录</text>
        </view>
        <view class="hm-sep" />
        <view class="hm-item">
          <view class="hm-val-row">
            <text class="hm-val num">{{ overview && overview.streak_days ? overview.streak_days : 0 }}</text>
            <text class="hm-unit">天</text>
          </view>
          <text class="hm-label">连续打卡</text>
        </view>
        <view class="hm-sep" />
        <view class="hm-item" @click="goHealth">
          <view class="hm-val-row">
            <text class="hm-val num">{{ plan && plan.bmi != null ? plan.bmi : "--" }}</text>
          </view>
          <text class="hm-label">{{ plan && plan.bmi_level ? "BMI · " + plan.bmi_level : "BMI 指数" }}</text>
        </view>
      </view>
    </view>

    <!-- 底部弹层：编辑资料入口（修改头像 / 修改昵称） -->
    <template v-if="heroSheetOpen">
      <view class="sheet-mask" @click="closeHeroSheet" @touchmove.stop="noop" />
      <view class="sheet" @click.stop>
        <view class="sheet-grab" />
        <view class="sheet-title">编辑资料</view>
        <button class="sheet-opt hit" hover-class="opt-hover" open-type="chooseAvatar" @chooseavatar="onChooseWechatAvatar">
          <view class="sheet-opt-ico mint">
            <AppIcon name="camera" size="32" color="var(--brand)" />
          </view>
          <text class="sheet-opt-txt">修改头像</text>
          <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
        </button>
        <view class="sheet-opt hit" hover-class="opt-hover" @click="openNickDialog" aria-label="修改昵称" role="button">
          <view class="sheet-opt-ico cyan">
            <AppIcon name="edit" size="32" color="var(--icon-water)" />
          </view>
          <text class="sheet-opt-txt">修改昵称</text>
          <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
        </view>
        <view class="sheet-cancel hit" hover-class="opt-hover" @click="closeHeroSheet" aria-label="取消" role="button">
          <text>取消</text>
        </view>
      </view>
    </template>

    <!-- 居中对话框：修改昵称（type=nickname，键盘上方可一键用微信昵称） -->
    <template v-if="nickDialogOpen">
      <view class="dlg-mask" @click="closeNickDialog" @touchmove.stop="noop" />
      <view class="dlg" @click.stop>
        <text class="dlg-title">修改昵称</text>
        <input
          class="dlg-input"
          type="nickname"
          v-model="nicknameDraft"
          maxlength="20"
          placeholder="输入昵称，或用键盘上方的微信昵称"
          placeholder-class="dlg-ph"
          confirm-type="done"
          :focus="nickDialogOpen"
          @confirm="commitNickname"
        />
        <view class="dlg-actions">
          <view class="dlg-btn hit" hover-class="opt-hover" @click="closeNickDialog" aria-label="取消" role="button">
            <text>取消</text>
          </view>
          <view class="dlg-btn primary hit" hover-class="pill-hover" @click="commitNickname" aria-label="保存昵称" role="button">
            <text>{{ nicknameSaving ? "保存中…" : "保存" }}</text>
          </view>
        </view>
      </view>
    </template>

    <!-- ============ 分组一：健康与目标 ============ -->
    <view class="card-panel menu-group-card">
      <view class="menu" hover-class="row-hover" @click="goInfo">
        <view class="menu-left">
          <view class="menu-ico profile">
            <AppIcon name="user-edit" size="36" color="var(--icon-water)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title">个人资料</text>
            <text class="menu-sub">{{ profileSummary }}</text>
          </view>
        </view>
        <text class="status-pill warn" v-if="!profileDone">去完善</text>
        <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
      </view>

      <view class="menu" hover-class="row-hover" @click="goHealth">
        <view class="menu-left">
          <view class="menu-ico health">
            <AppIcon name="heartbeat" size="36" color="var(--icon-danger)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title">我的健康档案</text>
            <text class="menu-sub">{{ healthSummary }}</text>
          </view>
        </view>
        <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
      </view>

      <view class="menu" hover-class="row-hover" @click="goGoal">
        <view class="menu-left">
          <view class="menu-ico goal">
            <AppIcon name="flag" size="36" color="var(--icon-exercise)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title">减重目标</text>
            <text class="menu-sub">{{ goalSummary }}</text>
          </view>
        </view>
        <text class="status-pill" :class="{ muted: !hasGoal }">{{ hasGoal ? "进行中" : "去设置" }}</text>
        <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
      </view>

      <navigator url="/pages/report/report" class="menu" hover-class="row-hover">
        <view class="menu-left">
          <view class="menu-ico week">
            <AppIcon name="report-analytics" size="36" color="var(--brand)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title">我的周报</text>
            <text class="menu-sub">每周回顾 · 可保存分享图</text>
          </view>
        </view>
        <AppIcon name="chevron-right" size="26" color="var(--ink-4)" />
      </navigator>
    </view>

    <!-- ============ 分组二：偏好与数据 ============ -->
    <view class="card-panel menu-group-card">
      <view class="menu" role="group" aria-label="体重单位切换">
        <view class="menu-left">
          <view class="menu-ico unit">
            <AppIcon name="weight" size="36" color="var(--icon-ai)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title">体重单位</text>
            <text class="menu-sub">统一使用{{ weightUnitLabel }}输入与展示</text>
          </view>
        </view>
        <view class="unit-switch">
          <view
            class="unit-option"
            :class="{ on: weightUnit === WEIGHT_UNIT_JIN }"
            role="radio"
            :aria-checked="weightUnit === WEIGHT_UNIT_JIN"
            @click.stop="changeWeightUnit(WEIGHT_UNIT_JIN)"
          >斤</view>
          <view
            class="unit-option"
            :class="{ on: weightUnit === WEIGHT_UNIT_KG }"
            role="radio"
            :aria-checked="weightUnit === WEIGHT_UNIT_KG"
            @click.stop="changeWeightUnit(WEIGHT_UNIT_KG)"
          >公斤</view>
        </view>
      </view>

      <view
        class="menu clear-data"
        :class="{ disabled: clearingData }"
        hover-class="row-hover"
        @click="confirmClearData"
        role="button"
        :aria-disabled="clearingData"
      >
        <view class="menu-left">
          <view class="menu-ico clear">
            <AppIcon name="alert-circle" size="36" color="var(--icon-danger)" />
          </view>
          <view class="menu-txt">
            <text class="menu-title danger">清除数据</text>
            <text class="menu-sub">删除全部体重、饮食、运动和步数记录</text>
          </view>
        </view>
        <text class="clear-status" v-if="clearingData">清除中…</text>
        <AppIcon v-else name="chevron-right" size="26" color="var(--ink-4)" />
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watchEffect } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { authApi, recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { syncTabBar, setTabBarHidden } from "@/utils/tabbar";
import { today } from "@/utils/date";
import {
  WEIGHT_UNIT_JIN,
  WEIGHT_UNIT_KG,
  formatWeight,
  setWeightUnit,
  weightUnit,
  weightUnitLabel,
} from "@/utils/weight-unit";
import { pauseWerunAutoSync } from "@/utils/werun";
import AppIcon from "@/components/AppIcon.vue";
import T from "@/styles/tokens";

const user = useUserStore();
const todayStr = today(); // 本地时区的今天（toISOString 是 UTC，凌晨会差一天）

const activityLabels = ["久坐少动", "轻度活动", "中度活动", "高活动量", "运动员级"];

const form = ref({ gender: 1, birthday: "", height_cm: "", activity_level: 1 });
const goal = ref(null);
const plan = ref(null);
const overview = ref(null);
// 昵称编辑走居中对话框（openNickDialog / commitNickname），draft 在弹层打开时回填
const nicknameDraft = ref("");
const nicknameSaving = ref(false);
// 头像就地编辑保存中的标志
const avatarSaving = ref(false);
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
// 「我的健康档案」菜单摘要：BMI 是档案的主指标，缺资料时退化成引导文案
const healthSummary = computed(() => {
  const p = plan.value;
  if (!p || p.bmi == null) return "补全身高体重后生成";
  return `BMI ${p.bmi}${p.bmi_level ? " · " + p.bmi_level : ""}`;
});
const lostText = computed(() => {
  const v = overview.value?.total_lost;
  return v == null ? "--" : Number(v).toFixed(1);
});

// 微信 chooseAvatar 回调：用户从官方面板选了头像（含微信头像 / 相册 / 拍照），立即上传保存
function onChooseWechatAvatar(e) {
  closeHeroSheet(); // 从弹层进的，选完头像把弹层收掉
  if (e.detail && e.detail.avatarUrl) saveAvatar(e.detail.avatarUrl);
}
// 头像 base64 上限 90KiB（服务端限制 96KiB，留出 JSON 包装余量）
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
    if (profile) user.profile = profile;
    // 不先清缓存：拉取期间继续显示旧头像，新 data URI 到了自然替换，避免闪回占位符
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
// ---- 头像 / 昵称编辑入口 ----
// 底部弹层：点 hero 右侧箭头弹出
const heroSheetOpen = ref(false);
function openHeroSheet() {
  heroSheetOpen.value = true;
}
function closeHeroSheet() {
  heroSheetOpen.value = false;
}
// 居中对话框：修改昵称（替代旧的就地编辑）
const nickDialogOpen = ref(false);
function openNickDialog() {
  heroSheetOpen.value = false;
  nicknameDraft.value = user.profile?.nickname || "";
  nickDialogOpen.value = true;
}
function closeNickDialog() {
  if (nicknameSaving.value) return; // 保存中不允许关，防丢改动
  nickDialogOpen.value = false;
}
// 弹层 / 对话框任一打开就隐藏自定义 tabBar（自定义组件必须走 setTabBarHidden）
watchEffect(() => {
  setTabBarHidden(heroSheetOpen.value || nickDialogOpen.value);
});
function noop() {}
async function commitNickname() {
  if (nicknameSaving.value) return;
  const nick = nicknameDraft.value.trim();
  if (!nick) {
    uni.showToast({ title: "昵称不能为空", icon: "none" });
    return;
  }
  if (nick === (user.profile?.nickname || "")) {
    nickDialogOpen.value = false;
    return;
  }
  nicknameSaving.value = true;
  try {
    await user.ensureLogin();
    const profile = await user.saveProfile({ nickname: nick });
    if (profile) user.profile = profile;
    nickDialogOpen.value = false;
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
  // 统一先进目标页：没设过目标由它展示空态引导，再点「开始设定」进设定页
  uni.navigateTo({ url: "/pages/profile/goal" });
}
function goInfo() {
  uni.navigateTo({ url: "/pages/profile/info" });
}
function changeWeightUnit(unit) {
  if (weightUnit.value === unit) return;
  setWeightUnit(unit);
  uni.showToast({ title: `已切换为${weightUnitLabel.value}`, icon: "none" });
}
function goCustom() {
  uni.navigateTo({ url: "/pages/record/food-custom" });
}
function goHealth() {
  uni.navigateTo({ url: "/pages/profile/health" });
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
    content: "将删除你的体重、饮食、运动和步数记录，以及减重目标。账号与个人资料会保留，微信步数以后可手动重新同步。",
    confirmText: "继续",
    cancelText: "取消",
    confirmColor: T.danger,
  });
  if (!continueDelete) return;

  const confirmed = await showConfirm({
    title: "再次确认删除",
    content: "记录与减重目标删除后无法恢复，确定要继续吗？",
    confirmText: "确定删除",
    cancelText: "我再想想",
    confirmColor: T.danger,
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
    // 目标行也随记录一起删了，这里要重新拉一次，菜单才会回到「去设置」
    overview.value = null;
    goal.value = null;
    try {
      const [nextOverview, nextPlan, nextGoal] = await Promise.all([
        statsApi.overview(),
        statsApi.plan(),
        authApi.getGoal().catch(() => null),
      ]);
      overview.value = nextOverview;
      plan.value = nextPlan;
      goal.value = nextGoal;
      user.goal = nextGoal;
    } catch (refreshError) {
      console.error("清除后刷新统计失败", refreshError);
    }
    toastOptions = { title: "记录与目标已清除", icon: "success" };
  } catch (error) {
    console.error(error);
    toastOptions = { title: "清除失败，请稍后重试", icon: "none" };
  } finally {
    uni.hideLoading();
    clearingData.value = false;
  }
  if (toastOptions) uni.showToast(toastOptions);
}

async function load() {
  try {
    await user.ensureLogin();
    // 头像接口数据量大（base64），不放进串行链：
    // 页面先用本地缓存秒显，拉到新头像由响应式渲染自动替换
    avatarBroken.value = false;
    user.loadAvatarData();
    // 每次进页强制刷新微信资料（昵称/头像可能在授权页被改过）
    await user.loadProfile();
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

  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  syncTabBar("pages/profile/profile");
  load();
});

</script>

<style scoped lang="scss">
.page {
  --pf-r: 32rpx;
  --pf-r-inner: 22rpx;
  --pf-gap: 24rpx;
  --pf-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);

  min-height: 100vh;
  padding: 16rpx 28rpx calc(156rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 240rpx, #f5f7f6 460rpx);
  box-sizing: border-box;
}
.num {
  font-variant-numeric: tabular-nums;
}

/* 通用精致白卡（与首页/记录页 100% 统一） */
.card-panel {
  position: relative;
  overflow: hidden;
  border-radius: var(--pf-r);
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--pf-shadow);
  box-sizing: border-box;
}
.card-panel + .card-panel {
  margin-top: var(--pf-gap);
}
.pill-hover {
  opacity: 0.78;
  transform: scale(0.97);
}
.opt-hover {
  opacity: 0.76;
}
.row-hover {
  background: #f8faf9;
}

/* ============ 顶部个人主页卡 ============ */
.profile-hero {
  padding: 30rpx 28rpx 26rpx;
}
.hero-glow {
  position: absolute;
  top: -70rpx;
  right: -50rpx;
  width: 260rpx;
  height: 260rpx;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(49, 164, 124, 0.11) 0%, rgba(49, 164, 124, 0) 72%);
  pointer-events: none;
  z-index: 1;
}
.hero-top {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 22rpx;
}
.hero-avatar-btn {
  position: relative;
  margin: 0;
  padding: 0;
  border-radius: 30rpx;
  line-height: 1;
  background: transparent;
  border: none;
  overflow: visible;
  flex-shrink: 0;
}
button.hero-avatar-btn::after {
  display: none;
}
.hero-avatar,
.hero-avatar-img {
  width: 116rpx;
  height: 116rpx;
  border-radius: 30rpx;
  background: var(--surface);
  border: 4rpx solid var(--surface);
  box-shadow: 0 8rpx 22rpx rgba(49, 164, 124, 0.18);
  box-sizing: border-box;
  display: block;
}
.hero-avatar-ph {
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(145deg, #dcf6eb 0%, #effaf5 100%);
  .hero-avatar-char {
    font-size: 48rpx;
    font-weight: 700;
    color: var(--brand);
  }
}
.avatar-cam-dot {
  position: absolute;
  right: -4rpx;
  bottom: -4rpx;
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  border: 3rpx solid var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4rpx 10rpx rgba(49, 164, 124, 0.3);
}
.hero-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}
.hero-name {
  font-size: 36rpx;
  font-weight: 700;
  color: var(--ink);
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.25;
  letter-spacing: -0.3rpx;
}
.hero-sub {
  font-size: 23rpx;
  font-weight: 400;
  color: var(--ink-3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hero-edit-pill {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  height: 56rpx;
  padding: 0 20rpx;
  border-radius: var(--r-pill);
  background: var(--color-primary-pale);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
  font-size: 23rpx;
  font-weight: 600;
  color: var(--brand-700);
}

/* 个人成就三栏数据条 */
.hero-metrics {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  margin-top: 26rpx;
  padding: 20rpx 12rpx;
  border-radius: var(--pf-r-inner);
  background: #f6f9f8;
}
.hm-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
}
.hm-val-row {
  display: flex;
  align-items: baseline;
  gap: 4rpx;
}
.hm-val {
  font-size: 36rpx;
  line-height: 1.08;
  font-weight: 800;
  color: var(--ink);
  letter-spacing: -0.5rpx;
  &.hl {
    color: var(--brand-700);
  }
}
.hm-unit {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.hm-label {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
  white-space: nowrap;
}
.hm-sep {
  width: 2rpx;
  height: 44rpx;
  background: #e4eae7;
  flex-shrink: 0;
}

/* ============ 分组菜单卡 ============ */
.menu-group-card {
  padding: 6rpx 0;
}
.menu {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 22rpx 28rpx;
  box-sizing: border-box;
  &::after {
    content: "";
    position: absolute;
    left: 120rpx;
    right: 28rpx;
    bottom: 0;
    height: 1rpx;
    background: var(--line);
  }
  &:last-child::after {
    display: none;
  }
}
.menu-left {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}
.menu-ico {
  width: 72rpx;
  height: 72rpx;
  border-radius: 22rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20rpx;
  flex-shrink: 0;
  box-sizing: border-box;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
  &.profile {
    background: linear-gradient(145deg, #ddf4f8 0%, #f0fafc 100%);
    border: 1rpx solid rgba(72, 183, 200, 0.18);
  }
  &.health {
    background: linear-gradient(145deg, #fde9e8 0%, #fff6f5 100%);
    border: 1rpx solid rgba(229, 106, 99, 0.18);
  }
  &.goal {
    background: linear-gradient(145deg, #e0edfe 0%, #f2f7ff 100%);
    border: 1rpx solid rgba(98, 157, 242, 0.18);
  }
  &.week {
    background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
    border: 1rpx solid rgba(49, 164, 124, 0.16);
  }
  &.unit {
    background: linear-gradient(145deg, #eeeaff 0%, #f8f6ff 100%);
    border: 1rpx solid rgba(139, 124, 246, 0.18);
  }
  &.clear {
    background: linear-gradient(145deg, #fde9e8 0%, #fff6f5 100%);
    border: 1rpx solid rgba(229, 106, 99, 0.18);
  }
}
.menu-txt {
  flex: 1;
  min-width: 0;
  padding-right: 12rpx;
}
.menu-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.35;
}
.menu-sub {
  display: block;
  font-size: 23rpx;
  font-weight: 400;
  color: var(--ink-3);
  margin-top: 4rpx;
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.menu-title.danger {
  color: var(--danger);
}
.clear-data.disabled {
  opacity: 0.55;
  pointer-events: none;
}
.clear-status {
  flex-shrink: 0;
  color: var(--danger);
  font-size: 23rpx;
  font-weight: 500;
}
.status-pill {
  flex-shrink: 0;
  margin-right: 10rpx;
  color: var(--brand-700);
  background: var(--color-primary-soft);
  font-size: 22rpx;
  font-weight: 600;
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
  &.warn {
    color: var(--icon-food);
    background: var(--color-food-soft);
  }
  &.muted {
    color: var(--ink-2);
    background: var(--color-surface-soft);
  }
}

/* 体重单位切换分段胶囊 */
.unit-switch {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 6rpx;
  margin-left: 12rpx;
  border-radius: var(--r-pill);
  background: #f2f5f4;
  border: 1rpx solid rgba(24, 33, 30, 0.04);
}
.unit-option {
  min-width: 72rpx;
  height: 48rpx;
  padding: 0 12rpx;
  box-sizing: border-box;
  border-radius: var(--r-pill);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--ink-3);
  font-size: 24rpx;
  font-weight: 500;
  transition: color 0.2s, background 0.2s;
  &.on {
    color: var(--on-brand);
    background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
    font-weight: 600;
    box-shadow: 0 4rpx 12rpx rgba(49, 164, 124, 0.24);
  }
}

/* ============ 编辑资料：底部弹层 + 居中昵称对话框 ============ */
.sheet-mask {
  position: fixed;
  inset: 0;
  z-index: 98;
  background: var(--color-text-alpha-0-45);
  animation: sheet-fade var(--d-fast) var(--e-out);
}
.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
  background: var(--surface);
  border-radius: 36rpx 36rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -16rpx 48rpx var(--color-text-alpha-0-14);
  animation: sheet-up var(--d-base) var(--e-out);
}
.sheet-grab {
  width: 72rpx;
  height: 8rpx;
  border-radius: var(--r-pill);
  background: var(--line-strong);
  margin: 6rpx auto 22rpx;
}
.sheet-title {
  display: block;
  text-align: center;
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
  margin-bottom: 24rpx;
}
.sheet-opt {
  display: flex;
  align-items: center;
  gap: 18rpx;
  width: 100%;
  box-sizing: border-box;
  margin: 0 0 14rpx;
  padding: 24rpx 24rpx;
  border: 1rpx solid rgba(24, 33, 30, 0.04);
  border-radius: 24rpx;
  background: #f6f9f8;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.2;
  text-align: left;
}
.sheet-opt::after {
  display: none;
}
.sheet-opt-ico {
  width: 60rpx;
  height: 60rpx;
  border-radius: 18rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  &.mint {
    background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
  }
  &.cyan {
    background: linear-gradient(145deg, #ddf4f8 0%, #f0fafc 100%);
  }
}
.sheet-opt-txt {
  flex: 1;
}
.sheet-cancel {
  margin-top: 18rpx;
  height: 86rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 24rpx;
  background: #f3f6f5;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}

.dlg-mask {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: var(--color-text-alpha-0-45);
  animation: sheet-fade var(--d-fast) var(--e-out);
}
.dlg {
  position: fixed;
  z-index: 101;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 600rpx;
  box-sizing: border-box;
  background: var(--surface);
  border-radius: 32rpx;
  padding: 36rpx 30rpx 28rpx;
  box-shadow: 0 24rpx 64rpx rgba(24, 33, 30, 0.18);
  animation: sheet-fade var(--d-base) var(--e-out);
}
.dlg-title {
  display: block;
  text-align: center;
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
  margin-bottom: 24rpx;
}
.dlg-input {
  width: 100%;
  box-sizing: border-box;
  height: 86rpx;
  padding: 0 24rpx;
  border: 1rpx solid var(--line);
  border-radius: 20rpx;
  background: #f5f8f7;
  font-size: 28rpx;
  color: var(--ink);
  text-align: center;
}
.dlg-ph {
  color: var(--ink-3);
}
.dlg-actions {
  display: flex;
  gap: 18rpx;
  margin-top: 28rpx;
}
.dlg-btn {
  flex: 1;
  height: 82rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 22rpx;
  background: #f3f6f5;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.dlg-btn.primary {
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  box-shadow: 0 8rpx 20rpx rgba(49, 164, 124, 0.24);
}
.dlg-btn[disabled],
.dlg-btn.primary[disabled] {
  opacity: 0.6;
}
@keyframes sheet-fade {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}
@keyframes sheet-up {
  from {
    transform: translateY(100%);
  }
  to {
    transform: translateY(0);
  }
}
</style>
