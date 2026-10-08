<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="自定义食物" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-amber" />
          <text class="card-title">新增自定义食物</text>
        </view>
      </view>
      <text class="sub">按你平时怎么吃来填就行,记的时候选份数</text>

      <view class="field">
        <text class="label">名称</text>
        <input class="input" v-model="form.name" placeholder="例如 妈妈做的红烧排骨" />
      </view>

      <view class="field-row">
        <view class="field flex1">
          <text class="label">份量单位</text>
          <input class="input" v-model="form.common_unit" placeholder="碗" />
        </view>
        <view class="field flex1">
          <text class="label">1{{ form.common_unit || "份" }}多少克</text>
          <input class="input" type="digit" v-model="form.unit_weight_g" placeholder="400" />
        </view>
      </view>

      <view class="field">
        <view class="kcal-head">
          <text class="label">热量</text>
          <view class="km-switch">
            <view
              class="km"
              :class="{ on: kcalMode === 'serving' }"
              @click="kcalMode = 'serving'"
            >
              按一份填
            </view>
            <view
              class="km"
              :class="{ on: kcalMode === 'per100' }"
              @click="kcalMode = 'per100'"
            >
              按 100g 填
            </view>
          </view>
        </view>
        <view class="input-wrap">
          <input
            class="input"
            type="digit"
            v-model="form.kcal"
            :placeholder="kcalMode === 'serving' ? '例如 520' : '例如 130'"
          />
          <text class="unit-suffix">{{ kcalMode === "serving" ? "千卡/份" : "千卡/100g" }}</text>
        </view>
        <text class="kcal-eq" v-if="kcalEq">{{ kcalEq }}</text>
      </view>

      <view class="macro-head">
        <text class="label macro-l">三大营养素（每 100g）</text>
        <text class="macro-tip">选填,填了趋势页更准确</text>
      </view>
      <view class="macro-row">
        <view class="macro-item">
          <view class="macro-dot p" />
          <text class="macro-name">蛋白质</text>
          <input class="input mini" type="digit" v-model="form.protein" placeholder="0" />
          <text class="macro-unit">g</text>
        </view>
        <view class="macro-item">
          <view class="macro-dot c" />
          <text class="macro-name">碳水</text>
          <input class="input mini" type="digit" v-model="form.carbs" placeholder="0" />
          <text class="macro-unit">g</text>
        </view>
        <view class="macro-item">
          <view class="macro-dot f" />
          <text class="macro-name">脂肪</text>
          <input class="input mini" type="digit" v-model="form.fat" placeholder="0" />
          <text class="macro-unit">g</text>
        </view>
      </view>

      <button class="btn" @click="save">保存</button>
      <text class="hint">只填热量也能用,三大营养素可以留空</text>
    </view>

    <view class="card" v-if="list.length">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">我的自定义食物</text>
        </view>
        <text class="count-tag">{{ list.length }} 个</text>
      </view>
      <view class="row" v-for="f in list" :key="f.id">
        <view class="row-ico"><AppIcon name="tools-kitchen-2" size="38" color="var(--icon-food)" /></view>
        <view class="row-main">
          <text class="fname">{{ f.name }}</text>
          <text class="fsub">1{{ f.common_unit }} {{ f.unit_weight_g }}g · {{ f.calories_per_100g }} 千卡/100g</text>
          <text class="fsub2">≈ {{ servingKcal(f) }} 千卡/{{ f.common_unit }}</text>
        </view>
        <text class="del" @click="remove(f.id)">删除</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad, onShow } from "@dcloudio/uni-app";
import { foodApi } from "@/api";
import { useUserStore } from "@/store/user";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const list = ref([]);
// 从「选择食物」页进来创建的：保存完直接回去，新食物由那边的 onShow 拉回来
const fromSelect = ref(false);

onLoad((options = {}) => {
  fromSelect.value = options.from === "select";
});
// 用户手上通常只有「一份的热量」（菜单/经验），不该逼他先除以克重再乘 100
const kcalMode = ref("serving");
const emptyForm = () => ({
  name: "",
  kcal: "",
  protein: "0",
  fat: "0",
  carbs: "0",
  common_unit: "碗",
  unit_weight_g: "400",
});
const form = ref(emptyForm());

const round1 = (n) => Math.round(n * 10) / 10;

const kcalEq = computed(() => {
  const value = Number(form.value.kcal);
  const grams = Number(form.value.unit_weight_g);
  if (!form.value.kcal || !Number.isFinite(value) || value <= 0) return "";
  if (!Number.isFinite(grams) || grams <= 0) {
    return kcalMode.value === "serving" ? "填一下「1 份多少克」才能换算" : "";
  }
  const unit = form.value.common_unit || "份";
  return kcalMode.value === "serving"
    ? `≈ ${round1((value * 100) / grams)} 千卡/100g`
    : `1${unit} ${grams}g ≈ ${round1((value * grams) / 100)} 千卡`;
});

function servingKcal(f) {
  return Math.round((Number(f.calories_per_100g) * Number(f.unit_weight_g)) / 100);
}

async function save() {
  if (!form.value.name.trim()) {
    return uni.showToast({ title: "填个名字吧", icon: "none" });
  }
  const grams = Number(form.value.unit_weight_g);
  const raw = Number(form.value.kcal);
  let per100 = 0;
  if (kcalMode.value === "serving") {
    if (raw > 0 && (!Number.isFinite(grams) || grams <= 0)) {
      return uni.showToast({ title: "先填 1 份多少克", icon: "none" });
    }
    per100 = raw > 0 ? (raw * 100) / grams : 0;
  } else {
    per100 = Number.isFinite(raw) && raw > 0 ? raw : 0;
  }
  // 后端 calories_per_100g 上限 1000，超了会被 422 挡回来
  if (per100 > 1000) {
    return uni.showToast({ title: "换算后超过 1000 千卡/100g，检查一下数字", icon: "none" });
  }

  await foodApi.addCustom({
    name: form.value.name.trim(),
    calories_per_100g: round1(per100),
    protein: Number(form.value.protein) || 0,
    fat: Number(form.value.fat) || 0,
    carbs: Number(form.value.carbs) || 0,
    common_unit: form.value.common_unit || "份",
    unit_weight_g: Number.isFinite(grams) && grams > 0 ? grams : 100,
  });
  uni.showToast({ title: "已添加", icon: "success" });
  form.value = emptyForm();
  await load();
  if (fromSelect.value) {
    setTimeout(() => uni.navigateBack({ delta: 1 }), 300);
  }
}

async function remove(id) {
  await foodApi.delCustom(id);
  load();
}

async function load() {
  try {
    await user.ensureLogin();
    list.value = await foodApi.listCustom();
  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  load();
});
</script>

<style scoped lang="scss">
.page {
  padding: var(--gap-card) 0 64rpx;
  background: var(--bg);
  min-height: 100vh;
}
.card {
  background: var(--card);
  border-radius: var(--r-card);
  padding: var(--pad-card);
  margin: 0 var(--pad-x) var(--gap-card);
  box-shadow: var(--shadow-card);
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8rpx;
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
  &.c-amber {
    background: var(--amber);
  }
  &.c-green {
    background: var(--brand);
  }
}
.card-title {
  font-weight: 600;
  color: var(--ink);
}
.sub {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
  margin: 8rpx 0 24rpx;
}
.count-tag {
  font-size: 22rpx;
  color: var(--brand-deep);
  background: var(--brand-tint);
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
}

.field {
  margin-bottom: 24rpx;
}
.field-row {
  display: flex;
  gap: 20rpx;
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
.input-wrap {
  position: relative;
}
.input-wrap .input {
  padding-right: 170rpx;
}
.unit-suffix {
  position: absolute;
  right: 24rpx;
  top: 50%;
  transform: translateY(-50%);
  font-size: 24rpx;
  color: var(--ink-3);
}

/* 热量：按一份填 / 按 100g 填 */
.kcal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12rpx;
  .label {
    margin-bottom: 0;
  }
}
.km-switch {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 4rpx;
}
.km {
  padding: 8rpx 20rpx;
  font-size: 22rpx;
  color: var(--ink-3);
  border-radius: var(--r-pill);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--card);
    color: var(--brand);
    font-weight: 600;
    box-shadow: var(--shadow-card);
  }
}
.kcal-eq {
  display: block;
  margin-top: 12rpx;
  font-size: 22rpx;
  color: var(--brand-deep);
}

/* 三大营养素 */
.macro-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 12rpx;
  .label {
    margin-bottom: 0;
  }
  .macro-tip {
    font-size: 20rpx;
    color: var(--ink-3);
  }
}
.macro-row {
  display: flex;
  gap: 16rpx;
  margin-bottom: 24rpx;
}
.macro-item {
  flex: 1;
  position: relative;
  background: var(--surface-2);
  border-radius: var(--r-md);
  padding: 16rpx 16rpx 12rpx;
  .macro-dot {
    width: 12rpx;
    height: 12rpx;
    border-radius: 50%;
    margin-bottom: 8rpx;
    &.p {
      background: var(--color-protein);
    }
    &.c {
      background: var(--color-carb);
    }
    &.f {
      background: var(--color-fat);
    }
  }
  .macro-name {
    display: block;
    font-size: 20rpx;
    color: var(--ink-3);
    margin-bottom: 8rpx;
  }
}
.input.mini {
  height: 64rpx;
  padding: 0 16rpx;
  font-size: 28rpx;
  font-weight: 500;
  padding-right: 40rpx;
  background: var(--card);
}
.macro-unit {
  position: absolute;
  right: 24rpx;
  bottom: 32rpx;
  font-size: 20rpx;
  color: var(--ink-3);
  pointer-events: none;
}

.btn {
  width: 100%;
  height: 100rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 32rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 8rpx;
  box-shadow: var(--shadow-btn);
}
button.btn {
  line-height: 100rpx;
}
.hint {
  display: block;
  text-align: center;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 20rpx;
}

/* 我的自定义食物 */
.row {
  display: flex;
  align-items: center;
  padding: 24rpx 0;
  &:not(:last-child) {
    border-bottom: 1rpx solid var(--line);
  }
}
.row-ico {
  width: 68rpx;
  height: 68rpx;
  border-radius: 20rpx;
  background: var(--amber-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32rpx;
  margin-right: 20rpx;
  flex-shrink: 0;
}
.row-main {
  flex: 1;
  min-width: 0;
}
.fname {
  display: block;
  font-size: 28rpx;
  font-weight: 500;
  color: var(--ink);
}
.fsub {
  display: block;
  font-size: 20rpx;
  color: var(--ink-3);
  margin-top: 6rpx;
}
.fsub2 {
  display: block;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--brand-deep);
  margin-top: 4rpx;
}
.del {
  font-size: 24rpx;
  color: var(--red);
  padding: 8rpx 4rpx 8rpx 20rpx;
  flex-shrink: 0;
}
</style>
