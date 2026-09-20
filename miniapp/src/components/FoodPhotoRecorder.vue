<template>
  <view class="photo-rec">
    <!-- 入口条：卡片内嵌时显示；弹层里 autoOpen 直接展开，不显示入口条 -->
    <view v-if="!autoOpen" class="pr-entry" @click="toggle" role="button" :aria-expanded="expanded ? 'true' : 'false'">
      <view class="pr-entry-ico"><AppIcon name="camera" size="40" variant="brand" /></view>
      <view class="pr-entry-txt">
        <text class="pr-entry-title">拍照记饮食</text>
        <text class="pr-entry-sub">{{ entrySub }}</text>
      </view>
      <view class="pr-badge">
        <AppIcon name="sparkles" size="26" color="var(--icon-ai)" />
        <text class="pr-badge-txt">AI</text>
      </view>
      <view class="pr-chev" :class="{ open: expanded }"><AppIcon name="chevron-down" size="32" /></view>
    </view>

    <view v-show="expanded" class="pr-body">
      <!-- ========== 形态一：还没选照片 ========== -->
      <block v-if="!photoPath">
        <view
          class="pr-shoot"
          hover-class="pr-shoot-hover"
          :class="{ disabled: busy }"
          @click="choose('camera')"
        >
          <AppIcon name="camera" size="76" variant="brand" />
          <text class="pr-shoot-main">{{ choosing ? '正在打开相机…' : '拍下这一餐' }}</text>
          <text class="pr-shoot-sub">俯拍、光线足，识别更准</text>
        </view>
        <view class="pr-alt">
          <button class="pr-link" :disabled="busy" @click="choose('album')">
            <AppIcon name="photo" size="30" variant="brand" />
            <text class="pr-link-txt">从相册选一张</text>
          </button>
        </view>
        <text class="pr-note">照片会上传识别服务，仅用于本次估算，不会存入你的相册。</text>
      </block>

      <!-- ========== 形态二：已选照片（识别中 / 有结果） ========== -->
      <block v-else>
        <view class="pr-shot">
          <image :src="photoPath" mode="aspectFit" class="pr-shot-img" />
          <view v-if="recognizing" class="pr-scan" />
          <view v-if="recognizing" class="pr-scan-tag"><text>{{ statusText }}</text></view>
        </view>

        <!-- 换图入口：拍照和相册都常驻，不能选完一张就只剩相机 -->
        <view class="pr-shot-acts">
          <button class="pr-mini" :disabled="busy" @click="choose('camera')">
            <AppIcon name="camera" size="28" variant="brand" />
            <text class="pr-mini-txt">重拍</text>
          </button>
          <button class="pr-mini" :disabled="busy" @click="choose('album')">
            <AppIcon name="photo" size="28" variant="brand" />
            <text class="pr-mini-txt">从相册换一张</text>
          </button>
        </view>

        <!-- 识别中：不占位，避免结果回来时高度跳变 -->
        <view v-if="recognizing && !items.length" class="pr-working">
          <view class="pr-bar"><view class="pr-bar-fill" /></view>
          <text class="pr-working-txt">{{ statusText }}</text>
        </view>

        <!-- 错误 -->
        <view v-if="error" class="pr-error">
          <AppIcon name="alert-circle" size="32" variant="amber" />
          <text class="pr-error-txt">{{ error }}</text>
        </view>
        <button v-if="error && !items.length && !recognizing" class="pr-mini pr-mini-block" @click="recognize">
          <AppIcon name="refresh" size="28" variant="brand" />
          <text class="pr-mini-txt">重新识别这张</text>
        </button>

        <!-- ========== 形态三：识别结果 ========== -->
        <block v-if="items.length">
          <view class="pr-target">
            <text class="pr-target-label">记到</text>
            <text class="pr-target-val">{{ targetText }}</text>
          </view>
          <text v-if="offTarget" class="pr-off">
            当前停在{{ curMealName }}，这条仍会存到{{ targetMealName }}。
          </text>

          <view class="pr-list">
            <view v-for="(item, index) in items" :key="item.key" class="pr-item">
              <view class="pr-item-top">
                <input
                  class="pr-name"
                  v-model="item.name"
                  maxlength="64"
                  :disabled="!!pendingSave"
                  placeholder="食物名称"
                  placeholder-class="pr-ph"
                  aria-label="食物名称"
                />
                <view class="pr-del hit" :class="{ disabled: !!pendingSave }" @click="remove(index)">
                  <AppIcon name="trash" size="34" variant="danger" />
                </view>
              </view>

              <view class="pr-item-mid">
                <view class="pr-stepper">
                  <view class="pr-step hit" @click="stepAmount(item, -1)">
                    <AppIcon name="minus" size="30" variant="brand" />
                  </view>
                  <view class="pr-amount-wrap">
                    <input
                      class="pr-amount"
                      type="digit"
                      v-model="item.amount_g"
                      :disabled="!!pendingSave"
                      aria-label="份量克数"
                    />
                    <text class="pr-amount-unit">克</text>
                  </view>
                  <view class="pr-step hit" @click="stepAmount(item, 1)">
                    <AppIcon name="plus" size="30" variant="brand" />
                  </view>
                </view>

                <view class="pr-density">
                  <text class="pr-density-txt">每 100 克</text>
                  <input
                    class="pr-density-input"
                    type="digit"
                    v-model="item.calories_per_100g"
                    :disabled="!!pendingSave"
                    aria-label="每 100 克热量"
                  />
                  <text class="pr-density-txt">千卡</text>
                </view>
              </view>

              <text class="pr-sub">
                这一份约 {{ Number.isFinite(photoCalories(item)) ? photoCalories(item) : '—' }} 千卡
              </text>
            </view>
          </view>

          <view class="pr-foot">
            <view class="pr-total">
              <text class="pr-total-label">本餐估算</text>
              <text class="pr-total-num">{{ total }}</text>
              <text class="pr-total-unit">千卡</text>
            </view>
            <text v-if="pendingSave && !saving" class="pr-retry">保存未确认，可重试；要改份量就换一张重新识别。</text>
            <button
              class="btn btn-primary pr-save"
              :disabled="busy || !valid"
              :loading="saving"
              @click="save"
            >
              {{ saving ? '正在记录' : pendingSave ? '重试保存' : '确认并记录这一餐' }}
            </button>
          </view>
        </block>
      </block>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { foodApi, recordApi } from "@/api";
import { prepareFoodPhoto, photoCalories, validPhotoFood, photoRequestId } from "@/utils/food-photo";

const props = defineProps({
  recordDate: { type: String, required: true },
  mealType: { type: Number, required: true },
  // 在底部弹层里使用：跳过入口条直接展开拍照区
  autoOpen: { type: Boolean, default: false },
});
const emit = defineEmits(["saved"]);
const mealNames = ["早餐", "午餐", "晚餐", "加餐"];
const WEEK = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];

const photoPath = ref("");
const items = ref([]);
const choosing = ref(false);
const recognizing = ref(false);
const saving = ref(false);
const error = ref("");
const statusText = ref("");
const targetDate = ref("");
const targetMeal = ref(2);
const pendingSave = ref(null);
const expanded = ref(props.autoOpen);
const busy = computed(() => choosing.value || recognizing.value || saving.value);
const valid = computed(() => items.value.length > 0 && items.value.every(validPhotoFood));
const total = computed(() => valid.value ? Math.round(items.value.reduce((n, item) => n + photoCalories(item), 0) * 10) / 10 : "—");

// 结果基于拍照那一刻的日期/餐次；若用户之后切了餐次，明确告知会存到哪，不静默改数据。
const offTarget = computed(() => Boolean(targetDate.value) && (targetDate.value !== props.recordDate || targetMeal.value !== props.mealType));
const curMealName = computed(() => mealNames[props.mealType - 1] || "");
const targetMealName = computed(() => mealNames[targetMeal.value - 1] || "");
const targetText = computed(() => {
  if (!targetDate.value) return "";
  const [y, m, d] = targetDate.value.split("-").map(Number);
  if (!y || !m || !d) return targetDate.value;
  return `${m}月${d}日 ${WEEK[new Date(y, m - 1, d).getDay()]} · ${targetMealName.value}`;
});
const entrySub = computed(() => {
  if (items.value.length) return `已识别 ${items.value.length} 项 · 待确认`;
  if (recognizing.value) return "正在识别…";
  return "对准这一餐，自动识别食物与热量";
});

function toggle() {
  expanded.value = !expanded.value;
}

function reset() {
  photoPath.value = "";
  items.value = [];
  error.value = "";
  pendingSave.value = null;
}

function remove(index) {
  if (pendingSave.value) return;
  items.value.splice(index, 1);
  if (!items.value.length) pendingSave.value = null;
}

// 份量是最高频的修正动作：给步进器，步长随量级放大（10 / 25 / 50 克）。
function stepAmount(item, dir) {
  if (pendingSave.value) return;
  const cur = Number(item.amount_g);
  if (!Number.isFinite(cur)) return;
  const stride = cur < 100 ? 10 : cur < 500 ? 25 : 50;
  let next = Math.min(5000, Math.max(1, cur + dir * stride));
  next = Math.round(next / 5) * 5;
  item.amount_g = String(Math.min(5000, Math.max(1, next)));
}

async function choose(source) {
  // 只看 busy：未保存成功的结果允许直接放弃换图，否则保存失败后换图按钮会点了没反应。
  if (busy.value) return;
  choosing.value = true;
  error.value = "";
  // 先快照日期/餐次。系统相机返回触发父页 onShow 时不会把历史补记改成今天。
  const date = props.recordDate;
  const meal = props.mealType;
  try {
    const config = await foodApi.photoConfig();
    if (!config.enabled) {
      error.value = "拍照识别暂未开通，可先使用下方快速记录或食物库。";
      return;
    }
    const path = await new Promise((resolve, reject) => {
      // 优先新版媒体选择器，旧基础库回退到 chooseImage。
      if (typeof wx !== "undefined" && wx.chooseMedia) {
        wx.chooseMedia({ count: 1, mediaType: ["image"], sourceType: [source], sizeType: ["compressed"],
          success: (res) => resolve(res.tempFiles[0].tempFilePath), fail: reject });
      } else {
        uni.chooseImage({ count: 1, sourceType: [source], sizeType: ["compressed"],
          success: (res) => resolve(res.tempFilePaths[0]), fail: reject });
      }
    });
    photoPath.value = path;
    items.value = [];
    pendingSave.value = null;
    targetDate.value = date;
    targetMeal.value = meal;
    expanded.value = true;
    await recognize();
  } catch (err) {
    const message = err.errMsg || err.message || "";
    if (!/cancel/i.test(message)) {
      error.value = /auth|permission|deny/i.test(message)
        ? "相机或相册权限未开启，请在微信设置中允许后重试。"
        : "无法选择照片，请重试。";
    }
  } finally {
    choosing.value = false;
  }
}

async function recognize() {
  if (recognizing.value || saving.value || pendingSave.value || !photoPath.value) return;
  recognizing.value = true;
  error.value = "";
  items.value = [];
  try {
    statusText.value = "正在处理照片…";
    const base64 = await prepareFoodPhoto(photoPath.value);
    statusText.value = "正在识别食物、估算热量…";
    const result = await foodApi.recognizePhoto(base64);
    if (!result.items?.length) throw new Error("没有识别到食物，请重新拍照");
    items.value = result.items.map((item, index) => ({ ...item, key: index }));
    expanded.value = true;
  } catch (err) {
    error.value = err.message || "识别失败，请检查网络后重试";
  } finally {
    recognizing.value = false;
  }
}

async function save() {
  if (busy.value || !valid.value) return;
  saving.value = true;
  error.value = "";
  if (!pendingSave.value) {
    pendingSave.value = {
      request_id: photoRequestId(), record_date: targetDate.value, meal_type: targetMeal.value,
      items: items.value.map((item) => ({ name: item.name.trim(), amount_g: Number(item.amount_g),
        calories_per_100g: Number(item.calories_per_100g) })),
    };
  }
  try {
    await recordApi.addPhotoMeal(pendingSave.value);
    const date = targetDate.value;
    reset();
    expanded.value = false;
    uni.showToast({ title: "已记录饮食和热量", icon: "success" });
    emit("saved", date);
  } catch (err) {
    error.value = err.message || "保存结果未确认，请重试";
  } finally {
    saving.value = false;
  }
}
</script>

<style scoped>
.photo-rec { margin-bottom: var(--gap-card); }

/* ---------- 入口条 ---------- */
.pr-entry {
  display: flex;
  align-items: center;
  gap: 20rpx;
  padding: 20rpx 24rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  transition: opacity var(--d-fast) var(--e-out);
}
.pr-entry:active { opacity: 0.7; }
.pr-entry-ico {
  width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.pr-entry-txt { flex: 1; min-width: 0; }
.pr-entry-title { display: block; font-size: 28rpx; font-weight: 600; color: var(--ink); }
.pr-entry-sub {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
}
.pr-badge {
  display: flex;
  align-items: center;
  gap: 6rpx;
  padding: 6rpx 14rpx;
  border-radius: var(--r-pill);
  background: var(--color-ai-soft);
  flex-shrink: 0;
}
.pr-badge-txt { font-size: 21rpx; font-weight: 700; color: var(--color-ai); }
.pr-chev { flex-shrink: 0; transition: transform var(--d-base) var(--e-out); }
.pr-chev.open { transform: rotate(180deg); }

.pr-body { margin-top: var(--gap-item); }

/* ---------- 形态一：拍摄入口 ---------- */
.pr-shoot {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  min-height: 280rpx;
  padding: 32rpx;
  border: 2rpx dashed var(--line-strong);
  border-radius: var(--r-md);
  background: var(--surface-2);
  transition: transform var(--d-fast) var(--e-out), opacity var(--d-fast) var(--e-out);
}
.pr-shoot-hover { transform: scale(0.985); }
.pr-shoot.disabled { opacity: 0.5; }
.pr-shoot-main { font-size: 32rpx; font-weight: 700; color: var(--brand); margin-top: 12rpx; }
.pr-shoot-sub { font-size: 22rpx; color: var(--ink-3); }
.pr-alt { display: flex; justify-content: center; margin-top: var(--gap-item); }
.pr-link {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin: 0;
  padding: 0 24rpx;
  min-height: var(--hit-min);
  background: transparent;
  font-size: 26rpx;
  font-weight: 600;
}
.pr-link::after { border: 0; }
.pr-link-txt { color: var(--brand); }
.pr-note { display: block; text-align: center; font-size: 21rpx; color: var(--ink-3); margin-top: var(--gap-label); }

/* ---------- 形态二：照片 + 识别态 ---------- */
.pr-shot { position: relative; border-radius: var(--r-md); overflow: hidden; background: var(--surface-2); }
.pr-shot-img { display: block; width: 100%; height: 320rpx; }
.pr-scan { position: absolute; inset: 0; overflow: hidden; }
.pr-scan::before {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  height: 140rpx;
  background: linear-gradient(180deg, var(--color-surface-alpha-0), var(--color-surface-alpha-0-45), var(--color-surface-alpha-0));
  animation: pr-scan 1.6s linear infinite;
}
@keyframes pr-scan {
  0% { transform: translateY(-140rpx); }
  100% { transform: translateY(320rpx); }
}
.pr-scan-tag {
  position: absolute;
  left: 50%;
  bottom: 20rpx;
  transform: translateX(-50%);
  padding: 8rpx 20rpx;
  border-radius: var(--r-pill);
  background: var(--color-text-alpha-0-72);
  font-size: 22rpx;
  color: var(--on-brand);
  white-space: nowrap;
}
.pr-shot-acts { display: flex; gap: var(--gap-item); margin-top: var(--gap-label); }

.pr-working { margin-top: var(--gap-item); }
.pr-bar { height: 8rpx; border-radius: var(--r-pill); background: var(--surface-2); overflow: hidden; }
.pr-bar-fill {
  display: block;
  width: 40%;
  height: 100%;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  animation: pr-bar 1.4s var(--e-out) infinite;
}
@keyframes pr-bar {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(250%); }
}
.pr-working-txt { display: block; margin-top: 12rpx; font-size: 23rpx; color: var(--ink-3); }

/* ---------- 错误 ---------- */
.pr-error {
  display: flex;
  align-items: flex-start;
  gap: 12rpx;
  margin-top: var(--gap-item);
  padding: 20rpx 24rpx;
  border-radius: var(--r-md);
  background: var(--amber-tint);
}
.pr-error-txt { flex: 1; font-size: 24rpx; line-height: 1.55; color: var(--ink-2); }
.pr-mini-block { width: 100%; margin-top: var(--gap-label); }
.pr-mini {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  margin: 0;
  min-height: 80rpx;
  padding: 0 20rpx;
  border: 1rpx solid var(--line-strong);
  border-radius: var(--r-md);
  background: var(--card);
  font-size: 25rpx;
  font-weight: 600;
}
.pr-mini::after { border: 0; }
.pr-mini[disabled] { opacity: 0.45; }
.pr-mini-txt { color: var(--brand); }

/* ---------- 形态三：结果 ---------- */
.pr-target {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: var(--gap-block);
  padding-bottom: var(--gap-label);
  border-bottom: 1rpx solid var(--line);
}
.pr-target-label { font-size: 24rpx; color: var(--ink-3); }
.pr-target-val { font-size: 28rpx; font-weight: 700; color: var(--ink); }
.pr-off { display: block; margin-top: 12rpx; font-size: 22rpx; color: var(--amber); }

.pr-item { padding: var(--gap-field) 0; border-bottom: 1rpx solid var(--line); }
.pr-item:last-child { border-bottom: 0; }
.pr-item-top { display: flex; align-items: center; gap: 12rpx; }
.pr-name {
  flex: 1;
  min-width: 0;
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  background: transparent;
  min-height: 72rpx;
}
.pr-ph { color: var(--ink-3); font-weight: 400; }
.pr-del { position: relative; display: flex; align-items: center; justify-content: center; width: 64rpx; flex-shrink: 0; }
.pr-del.disabled { opacity: 0.4; }

.pr-item-mid { display: flex; align-items: center; gap: 16rpx; margin-top: 12rpx; }
.pr-stepper {
  display: flex;
  align-items: center;
  gap: 4rpx;
  padding: 4rpx;
  border: 1rpx solid var(--line-strong);
  border-radius: var(--r-md);
  background: var(--card);
  flex-shrink: 0;
}
.pr-step { position: relative; display: flex; align-items: center; justify-content: center; width: 60rpx; height: 60rpx; }
.pr-amount-wrap { display: flex; align-items: baseline; justify-content: center; min-width: 120rpx; }
.pr-amount {
  width: 84rpx;
  min-height: 60rpx;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
  text-align: center;
  background: transparent;
  font-variant-numeric: tabular-nums;
}
.pr-amount-unit { font-size: 22rpx; color: var(--ink-3); }
.pr-density { flex: 1; min-width: 0; display: flex; align-items: center; gap: 8rpx; justify-content: flex-end; }
.pr-density-txt { font-size: 22rpx; color: var(--ink-3); white-space: nowrap; }
.pr-density-input {
  width: 96rpx;
  min-height: 60rpx;
  padding: 0 12rpx;
  font-size: 26rpx;
  color: var(--ink-2);
  text-align: center;
  background: var(--surface-2);
  border: 1rpx solid var(--line);
  border-radius: var(--r-sm);
  font-variant-numeric: tabular-nums;
}
.pr-sub { display: block; text-align: right; margin-top: 12rpx; font-size: 24rpx; color: var(--ink-2); }

.pr-foot { margin-top: var(--gap-item); }
.pr-total { display: flex; align-items: baseline; justify-content: center; gap: 10rpx; }
.pr-total-label { font-size: 24rpx; color: var(--ink-3); }
.pr-total-num { font-size: 44rpx; font-weight: 700; color: var(--ink); font-variant-numeric: tabular-nums; letter-spacing: -1rpx; }
.pr-total-unit { font-size: 24rpx; color: var(--ink-3); }
.pr-retry { display: block; margin-top: 12rpx; text-align: center; font-size: 22rpx; color: var(--amber); }
.pr-save { margin-top: var(--gap-item); width: 100%; }
</style>
