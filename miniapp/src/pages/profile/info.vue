<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="个人资料" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- ============ 基础资料 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge water-bg">
            <AppIcon name="user-edit" size="32" color="var(--icon-water)" />
          </view>
          <text class="card-title">基础资料</text>
        </view>
        <text class="head-hint">用于精准计算热量</text>
      </view>

      <view class="gender-grid" role="radiogroup" aria-label="性别">
        <view
          class="gcard male"
          :class="{ on: form.gender === 1 }"
          hover-class="card-press"
          role="radio"
          :aria-checked="form.gender === 1"
          @click="form.gender = 1"
        >
          <view class="g-ico-wrap male">
            <AppIcon name="gender-male" size="36" :color="form.gender === 1 ? '#4E8FF0' : 'var(--ink-3)'" />
          </view>
          <text class="g-txt">男生</text>
          <view class="check male" v-if="form.gender === 1">
            <AppIcon name="check" size="22" color="#FFFFFF" />
          </view>
        </view>
        <view
          class="gcard female"
          :class="{ on: form.gender === 2 }"
          hover-class="card-press"
          role="radio"
          :aria-checked="form.gender === 2"
          @click="form.gender = 2"
        >
          <view class="g-ico-wrap female">
            <AppIcon name="gender-female" size="36" :color="form.gender === 2 ? '#E26C9A' : 'var(--ink-3)'" />
          </view>
          <text class="g-txt">女生</text>
          <view class="check female" v-if="form.gender === 2">
            <AppIcon name="check" size="22" color="#FFFFFF" />
          </view>
        </view>
      </view>

      <view class="g2">
        <view class="metric-box">
          <text class="metric-label">年龄</text>
          <view class="metric-input-row">
            <input
              class="input num"
              type="number"
              v-model="form.age"
              placeholder="请输入"
              placeholder-class="ph"
            />
            <text class="unit">岁</text>
          </view>
        </view>
        <view class="metric-box">
          <text class="metric-label">身高</text>
          <view class="metric-input-row">
            <input
              class="input num"
              type="digit"
              inputmode="decimal"
              v-model="form.height_cm"
              placeholder="请输入"
              placeholder-class="ph"
            />
            <text class="unit">cm</text>
          </view>
        </view>
      </view>
    </view>

    <!-- ============ 日常活动量 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge exercise-bg">
            <AppIcon name="activity" size="32" color="var(--icon-exercise)" />
          </view>
          <text class="card-title">日常活动量</text>
        </view>
        <text class="head-hint">选最接近的一项</text>
      </view>

      <view class="act-grid" role="radiogroup" aria-label="日常活动量">
        <view
          class="aopt"
          v-for="a in acts"
          :key="a.v"
          :class="{ on: form.activity_level === a.v, wide: a.v === 5 }"
          hover-class="card-press"
          role="radio"
          :aria-checked="form.activity_level === a.v"
          @click="form.activity_level = a.v"
        >
          <template v-if="a.v === 5">
            <view class="wide-left">
              <view class="a-ico" :class="{ on: form.activity_level === a.v }">
                <AppIcon
                  :name="a.icon"
                  size="26"
                  :color="form.activity_level === a.v ? 'var(--brand-700)' : 'var(--ink-3)'"
                />
              </view>
              <view class="a-info">
                <text class="a-t">{{ a.t }}</text>
                <text class="a-s">{{ a.s }}</text>
              </view>
            </view>
            <view class="radio" :class="{ on: form.activity_level === a.v }">
              <AppIcon v-if="form.activity_level === a.v" name="check" size="20" color="#FFFFFF" />
            </view>
          </template>
          <template v-else>
            <view class="a-top">
              <view class="a-ico" :class="{ on: form.activity_level === a.v }">
                <AppIcon
                  :name="a.icon"
                  size="26"
                  :color="form.activity_level === a.v ? 'var(--brand-700)' : 'var(--ink-3)'"
                />
              </view>
              <view class="radio" :class="{ on: form.activity_level === a.v }">
                <AppIcon v-if="form.activity_level === a.v" name="check" size="20" color="#FFFFFF" />
              </view>
            </view>
            <view class="a-info">
              <text class="a-t">{{ a.t }}</text>
              <text class="a-s">{{ a.s }}</text>
            </view>
          </template>
        </view>
      </view>
    </view>

    <!-- ============ 底部固定保存栏 ============ -->
    <view class="save-bar">
      <view class="sb-l">
        <text class="sb-type num">{{ summaryMain }}</text>
        <text class="sb-sub">{{ summarySub }}</text>
      </view>
      <button class="sb-btn" hover-class="btn-hover" @click="save">保存资料</button>
    </view>
  </view>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { authApi } from "@/api";
import { useUserStore } from "@/store/user";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();

// 活动系数（与后端 calc.py ACTIVITY_FACTORS 一致）：1 久坐 2 轻度 3 中度 4 高度 5 极高
const acts = [
  { v: 1, icon: "walk", t: "久坐少动", s: "日常几乎不运动" },
  { v: 2, icon: "shoe", t: "轻度活动", s: "每周运动 1-3 次" },
  { v: 3, icon: "run", t: "中度活动", s: "每周运动 3-5 次" },
  { v: 4, icon: "bike", t: "高活动量", s: "每周运动 6-7 次" },
  { v: 5, icon: "trophy", t: "运动员级", s: "每天高强度训练" },
];

const form = ref({ gender: 0, age: "", height_cm: "", activity_level: 1 });

const actLabel = computed(
  () => acts.find((a) => a.v === form.value.activity_level)?.t || ""
);
const summaryMain = computed(() => {
  const f = form.value;
  const parts = [];
  parts.push(f.gender === 2 ? "女生" : f.gender === 1 ? "男生" : "未选性别");
  if (f.age) parts.push(f.age + "岁");
  if (f.height_cm) parts.push(f.height_cm + "cm");
  return parts.join(" · ");
});
const summarySub = computed(() =>
  actLabel.value ? `${actLabel.value} · 保存后热量预算同步更新` : "保存后热量预算同步更新"
);

function calcAge(birthday) {
  const b = new Date(birthday);
  const t = new Date();
  let age = t.getFullYear() - b.getFullYear();
  if (
    t.getMonth() + 1 < b.getMonth() + 1 ||
    (t.getMonth() + 1 === b.getMonth() + 1 && t.getDate() < b.getDate())
  )
    age--;
  return Math.max(age, 0);
}
function ageToBirthday(age) {
  const t = new Date();
  return `${t.getFullYear() - age}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
}

async function save() {
  const f = form.value;
  if (!f.gender) {
    uni.showToast({ title: "请先选择性别", icon: "none" });
    return;
  }
  try {
    await user.ensureLogin();
    await authApi.updateProfile({
      gender: f.gender,
      birthday: f.age ? ageToBirthday(Number(f.age)) : null,
      height_cm: f.height_cm ? Number(f.height_cm) : null,
      activity_level: f.activity_level,
    });
    uni.showToast({ title: "已保存", icon: "success" });
    setTimeout(() => uni.navigateBack(), 600);
  } catch (e) {
    console.error(e);
  }
}

onMounted(async () => {
  try {
    await user.ensureLogin();
    await user.loadProfile();
    const p = user.profile;
    if (p) {
      form.value = {
        gender: p.gender || 0,
        age: p.birthday ? String(calcAge(p.birthday)) : "",
        height_cm: p.height_cm != null ? String(p.height_cm) : "",
        activity_level: p.activity_level || 1,
      };
    }
  } catch (e) {
    console.error(e);
  }
});

</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  padding: 20rpx 28rpx calc(184rpx + env(safe-area-inset-bottom));
}
.num {
  font-variant-numeric: tabular-nums;
}
.ph {
  color: var(--ink-4);
  font-weight: 400;
}
.card-press {
  opacity: 0.85;
  transform: scale(0.98);
}
.btn-hover {
  opacity: 0.88;
  transform: scale(0.975);
}

/* ============ 卡片（对齐首页/我的 32rpx 精致规范） ============ */
.card {
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  padding: 28rpx;
  margin: 0 0 24rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
  box-sizing: border-box;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16rpx;
  margin-bottom: 24rpx;
}
.head-l {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.icon-badge {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-sizing: border-box;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
  &.water-bg {
    background: linear-gradient(145deg, #ddf4f8 0%, #f0fafc 100%);
    border: 1rpx solid rgba(72, 183, 200, 0.18);
  }
  &.exercise-bg {
    background: linear-gradient(145deg, #e0edfe 0%, #f2f7ff 100%);
    border: 1rpx solid rgba(98, 157, 242, 0.18);
  }
}
.card-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.2rpx;
}
.head-hint {
  font-size: 22rpx;
  font-weight: 400;
  color: var(--ink-3);
  flex-shrink: 0;
}

/* ============ 基础资料：性别双卡 + 年龄身高瓦片 ============ */
.gender-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16rpx;
  margin-bottom: 20rpx;
}
.gcard {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  padding: 26rpx 0 22rpx;
  border: 2rpx solid transparent;
  border-radius: 24rpx;
  background: #f6f9f8;
  box-sizing: border-box;
  transition: all var(--d-fast) var(--e-out);
  .g-txt {
    font-size: 28rpx;
    font-weight: 600;
    color: var(--ink-2);
  }
  &.male.on {
    border-color: #629df2;
    background: linear-gradient(145deg, #e8f2fe 0%, #f5f9ff 100%);
    box-shadow: 0 6rpx 18rpx rgba(98, 157, 242, 0.14);
    .g-txt {
      color: #2f6fd4;
      font-weight: 700;
    }
  }
  &.female.on {
    border-color: #e77fa8;
    background: linear-gradient(145deg, #fdeef5 0%, #fff7fa 100%);
    box-shadow: 0 6rpx 18rpx rgba(231, 127, 168, 0.16);
    .g-txt {
      color: #cc4e80;
      font-weight: 700;
    }
  }
}
.g-ico-wrap {
  width: 68rpx;
  height: 68rpx;
  border-radius: 50%;
  background: var(--surface);
  box-shadow: 0 4rpx 12rpx rgba(24, 33, 30, 0.05);
  display: flex;
  align-items: center;
  justify-content: center;
}
.check {
  position: absolute;
  top: 14rpx;
  right: 14rpx;
  width: 34rpx;
  height: 34rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  &.male {
    background: #4e8ff0;
  }
  &.female {
    background: #e26c9a;
  }
}

.g2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16rpx;
}
.metric-box {
  padding: 20rpx 24rpx 18rpx;
  border-radius: 22rpx;
  background: #f6f9f8;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  display: flex;
  flex-direction: column;
  gap: 8rpx;
  box-sizing: border-box;
}
.metric-label {
  font-size: 23rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.metric-input-row {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.input {
  flex: 1;
  min-width: 0;
  height: 54rpx;
  border: none;
  font-size: 40rpx;
  font-weight: 700;
  color: var(--ink);
  text-align: left;
  background: transparent;
}
.unit {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--ink-3);
  flex-shrink: 0;
}

/* ============ 日常活动量 ============ */
.act-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14rpx;
}
.aopt {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14rpx;
  padding: 20rpx 22rpx;
  border: 2rpx solid transparent;
  border-radius: 22rpx;
  background: #f6f9f8;
  box-sizing: border-box;
  transition: all var(--d-fast) var(--e-out);
  &.wide {
    grid-column: span 2;
    flex-direction: row;
    align-items: center;
    padding: 20rpx 22rpx;
  }
  .wide-left {
    display: flex;
    align-items: center;
    gap: 16rpx;
    min-width: 0;
  }
  .a-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12rpx;
  }
  .a-ico {
    width: 48rpx;
    height: 48rpx;
    border-radius: 15rpx;
    background: var(--surface);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2rpx 8rpx rgba(24, 33, 30, 0.04);
    &.on {
      background: rgba(49, 164, 124, 0.14);
      box-shadow: none;
    }
  }
  .a-info {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 4rpx;
  }
  .a-t {
    font-size: 27rpx;
    font-weight: 600;
    color: var(--ink);
    line-height: 1.3;
  }
  .a-s {
    font-size: 22rpx;
    font-weight: 400;
    color: var(--ink-3);
    line-height: 1.35;
  }
  .radio {
    width: 34rpx;
    height: 34rpx;
    border-radius: 50%;
    border: 2rpx solid var(--line-strong);
    background: var(--surface);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-sizing: border-box;
    transition: all var(--d-fast) var(--e-out);
    &.on {
      border-color: var(--brand);
      background: var(--brand);
    }
  }
  &.on {
    border-color: var(--brand);
    background: linear-gradient(145deg, #e5f7ef 0%, #f3fbf8 100%);
    box-shadow: 0 6rpx 16rpx rgba(49, 164, 124, 0.12);
    .a-t {
      color: var(--brand-700);
      font-weight: 700;
    }
  }
}

/* ============ 底部固定保存栏（磨砂玻璃圆角底栏） ============ */
.save-bar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  padding: 20rpx 28rpx calc(20rpx + env(safe-area-inset-bottom));
  background: rgba(255, 255, 255, 0.94);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  backdrop-filter: blur(20px) saturate(180%);
  border-radius: 32rpx 32rpx 0 0;
  border-top: 1rpx solid rgba(24, 33, 30, 0.05);
  box-shadow: 0 -8rpx 28rpx rgba(24, 33, 30, 0.06);
}
.sb-l {
  display: flex;
  flex-direction: column;
  gap: 4rpx;
  min-width: 0;
}
.sb-type {
  font-size: 28rpx;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.3;
}
.sb-sub {
  font-size: 22rpx;
  font-weight: 400;
  color: var(--ink-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sb-btn {
  flex-shrink: 0;
  margin: 0;
  padding: 0 44rpx;
  height: 84rpx;
  line-height: 84rpx;
  border-radius: var(--r-pill);
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 600;
  box-shadow: 0 10rpx 24rpx rgba(49, 164, 124, 0.28);
  &::after {
    display: none;
  }
}
</style>
