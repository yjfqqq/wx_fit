<template>
  <view class="photo-recorder">
    <view class="photo-head">
      <text class="photo-title">拍照记饮食</text>
      <text class="photo-tag">AI 估算</text>
    </view>
    <text class="photo-hint">拍下这一餐，自动识别食物与热量</text>
    <view class="photo-buttons">
      <button class="btn btn-soft" :disabled="busy || !!pendingSave" @click="choose('camera')">拍照识别</button>
      <button class="btn btn-ghost" :disabled="busy || !!pendingSave" @click="choose('album')">从相册选</button>
    </view>
    <text class="photo-privacy">选择的照片将发送至识别服务，仅用于本次识别。</text>
    <view v-if="photoPath" class="photo-preview">
      <image :src="photoPath" mode="aspectFit" class="food-image" />
      <text v-if="recognizing" class="photo-status">{{ statusText }}</text>
    </view>
    <view v-if="error" class="photo-error">
      <text>{{ error }}</text>
      <button v-if="photoPath && !items.length && !busy" class="btn btn-ghost" @click="recognize">重新识别</button>
    </view>
    <view v-if="items.length" class="photo-results">
      <text class="photo-target">记录到 {{ targetDate }} · {{ mealNames[targetMeal - 1] }}</text>
      <text class="photo-hint">份量与用油会影响热量，可修改食物、克数和热量。</text>
      <view class="photo-food" v-for="(item, index) in items" :key="item.key">
        <view class="food-name-row">
          <input class="input name-input" v-model="item.name" maxlength="64" :disabled="!!pendingSave" aria-label="食物名称" />
          <button class="remove-food" :disabled="!!pendingSave" @click="items.splice(index, 1)">移除</button>
        </view>
        <view class="food-fields">
          <view class="food-field">
            <text>份量（克）</text>
            <input class="input" type="digit" v-model="item.amount_g" :disabled="!!pendingSave" aria-label="份量克数" />
          </view>
          <view class="food-field">
            <text>热量（千卡 / 100克）</text>
            <input class="input" type="digit" v-model="item.calories_per_100g" :disabled="!!pendingSave" aria-label="每100克热量" />
          </view>
        </view>
        <text class="food-subtotal">这一份约 {{ Number.isFinite(photoCalories(item)) ? photoCalories(item) : '—' }} 千卡</text>
      </view>
      <view class="photo-total"><text>本餐估算</text><text>{{ total }} 千卡</text></view>
      <text v-if="pendingSave && !saving" class="photo-hint">保存结果尚未确认，请重试；同次提交不会重复记账。</text>
      <button class="btn btn-primary" :disabled="busy || !valid" :loading="saving" @click="save">
        {{ saving ? '正在记录' : pendingSave ? '重试保存' : '确认并记录这一餐' }}
      </button>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { foodApi, recordApi } from "@/api";
import { prepareFoodPhoto, photoCalories, validPhotoFood, photoRequestId } from "@/utils/food-photo";

const props = defineProps({ recordDate: { type: String, required: true }, mealType: { type: Number, required: true } });
const emit = defineEmits(["saved"]);
const mealNames = ["早餐", "午餐", "晚餐", "加餐"];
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
const busy = computed(() => choosing.value || recognizing.value || saving.value);
const valid = computed(() => items.value.length > 0 && items.value.every(validPhotoFood));
const total = computed(() => valid.value ? Math.round(items.value.reduce((n, item) => n + photoCalories(item), 0) * 10) / 10 : "—");

async function choose(source) {
  if (busy.value || pendingSave.value) return;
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
    targetDate.value = date;
    targetMeal.value = meal;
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
    items.value = [];
    photoPath.value = "";
    pendingSave.value = null;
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
.photo-recorder { padding: var(--pad-card); margin-bottom: var(--gap-card); border: 1rpx solid var(--line); border-radius: var(--r-md); background: var(--surface-2); }
.photo-head, .photo-total, .food-name-row { display: flex; align-items: center; justify-content: space-between; gap: var(--gap-item); }
.photo-title { font-size: 30rpx; font-weight: 600; color: var(--ink); }
.photo-tag { font-size: 22rpx; color: var(--brand); background: var(--brand-tint); padding: 4rpx 12rpx; border-radius: var(--r-pill); }
.photo-hint, .photo-privacy, .photo-target, .photo-status { display: block; font-size: 24rpx; color: var(--ink-3); margin-top: var(--gap-label); }
.photo-privacy { font-size: 21rpx; }
.photo-buttons, .food-fields { display: flex; gap: var(--gap-item); margin-top: var(--gap-item); }
.photo-buttons .btn { flex: 1; padding: 0 12rpx; font-size: 26rpx; }
.photo-preview { margin-top: var(--gap-field); text-align: center; }
.food-image { width: 100%; height: 280rpx; border-radius: var(--r-sm); }
.photo-status { color: var(--brand); }
.photo-error { color: var(--red); font-size: 24rpx; margin-top: var(--gap-item); }
.photo-error .btn { margin-top: var(--gap-item); }
.photo-target { font-weight: 600; color: var(--ink-2); }
.photo-food { border-bottom: 1rpx solid var(--line); padding: var(--gap-field) 0; }
.name-input { flex: 1; min-width: 0; }
.remove-food { margin: 0; padding: 0 12rpx; min-height: var(--hit-min); background: transparent; color: var(--red); font-size: 24rpx; line-height: var(--hit-min); }
.remove-food::after { border: 0; }
.food-field { flex: 1; min-width: 0; font-size: 22rpx; color: var(--ink-3); }
.food-field .input { margin-top: var(--gap-label); }
.input { padding: 18rpx 16rpx; font-size: 26rpx; }
.food-subtotal { display: block; text-align: right; color: var(--ink-2); font-size: 24rpx; margin-top: var(--gap-label); }
.photo-total { margin: var(--gap-field) 0; color: var(--brand); font-size: 30rpx; font-weight: 600; }
.photo-results > .btn { margin-top: var(--gap-item); padding: 0 16rpx; }
</style>
