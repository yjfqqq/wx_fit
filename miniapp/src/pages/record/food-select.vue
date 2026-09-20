<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="选择食物" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- ============ 三个 Tab：常吃 / 日常 / 自定义 ============ -->
    <view class="ftabs" role="tablist" aria-label="食物来源">
      <view
        v-for="t in TABS"
        :key="t.key"
        class="ftab"
        :class="{ on: activeTab === t.key }"
        role="tab"
        :aria-selected="activeTab === t.key"
        @click="switchTab(t.key)"
      >
        <text>{{ t.label }}</text>
      </view>
    </view>

    <!-- ============ 搜索（对当前 Tab 生效，不影响已选） ============ -->
    <view class="search">
      <AppIcon name="search" size="30" variant="default" />
      <input
        class="search-input"
        v-model="keyword"
        placeholder="搜索食物"
        placeholder-class="search-ph"
        confirm-type="search"
        maxlength="32"
        @input="onSearchInput"
        @confirm="applySearch"
      />
      <view v-if="keyword" class="search-clear hit" aria-label="清空搜索" @click="clearSearch">
        <text>×</text>
      </view>
    </view>

    <!-- ============ 日常分类：横向滚动，不换行 ============ -->
    <scroll-view
      v-if="activeTab === 'daily'"
      class="cats"
      scroll-x
      :show-scrollbar="false"
    >
      <view class="cats-inner">
        <view
          v-for="c in categories"
          :key="c"
          class="cat"
          :class="{ on: curCategory === c }"
          @click="pickCategory(c)"
        >
          <text>{{ c }}</text>
        </view>
      </view>
    </scroll-view>

    <!-- ============ 自定义 Tab：创建入口 ============ -->
    <view v-if="activeTab === 'custom'" class="ce" @click="goCreate">
      <view class="ce-plus">
        <AppIcon name="plus" size="30" variant="brand" />
      </view>
      <view class="ce-copy">
        <text class="ce-title">创建自定义食物</text>
        <text class="ce-sub">添加名称、份量和热量</text>
      </view>
      <AppIcon name="chevron-right" size="28" variant="default" />
    </view>

    <!-- ============ 食物列表：多选，选中态按 food.id 去重 ============ -->
    <view class="list">
      <view
        v-for="f in visibleList"
        :key="f.key"
        class="row"
        :class="{ sel: !!selected[f.key] }"
        @click="toggleSelect(f)"
      >
        <!-- 图片：有就用真实图，没有用项目统一的食物占位图 -->
        <image v-if="f.image" :src="f.image" class="row-img" mode="aspectFill" />
        <view v-else class="row-img ph" :class="{ 'ph-custom': f.is_custom }">
          <AppIcon name="tools-kitchen-2" size="44" color="var(--icon-food)" />
        </view>

        <view class="row-main">
          <view class="row-name-wrap">
            <text class="row-name ellipsis">{{ f.name }}</text>
            <!-- 收藏与选择完全独立：点星星只切收藏，stopPropagation 阻止冒泡到整行 -->
            <view
              class="row-star hit"
              :class="{ on: isFav(f.key) }"
              :aria-label="isFav(f.key) ? '取消常吃' : '加入常吃'"
              @click.stop="toggleFavorite(f)"
            >
              <AppIcon name="star" size="34" :variant="isFav(f.key) ? 'amber' : 'default'" />
            </view>
          </view>
          <text class="row-sub ellipsis">{{ f.sub }}</text>
        </view>

        <view class="row-right">
          <text class="row-kcal num">{{ f.kcalText }}</text>
          <view class="row-add" :class="{ on: !!selected[f.key] }">
            <AppIcon v-if="selected[f.key]" name="check" size="26" variant="white" />
            <AppIcon v-else name="plus" size="30" variant="green" />
          </view>
        </view>
      </view>

      <!-- 日常库较大，分页加载；点一下续接下一页 -->
      <view v-if="activeTab === 'daily' && hasMore" class="more" @click="loadMoreDaily">
        <text>{{ loadingMore ? "加载中…" : "加载更多" }}</text>
      </view>

      <view v-if="!visibleList.length" class="empty">
        <text class="empty-t">{{ emptyTitle }}</text>
        <text class="empty-s">{{ emptySub }}</text>
      </view>
    </view>
  </view>

  <!-- ============ 底部固定操作栏 ============ -->
  <view class="bar">
    <view class="bar-sum">
      <text class="bs-l">已选 {{ selectedCount }} 种</text>
      <text class="bs-v num">预计 {{ totalKcal }} 千卡<text class="bs-meal"> · 加入{{ mealLabel }}</text></text>
    </view>
    <view class="bar-btn" :class="{ off: !selectedCount }" @click="addSelected">
      <text>{{ adding ? "添加中…" : selectedCount ? `添加 ${selectedCount} 种` : "添加" }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad, onShow } from "@dcloudio/uni-app";
import { foodApi, recordApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();

// ---------------- 入参：tab / meal / date ----------------
const TABS = [
  { key: "favorite", label: "常吃" },
  { key: "daily", label: "日常" },
  { key: "custom", label: "自定义" },
];
const MEAL_LABELS = { 1: "早餐", 2: "午餐", 3: "晚餐", 4: "加餐" };

const activeTab = ref("favorite");
const mealType = ref(2);
const recordDate = ref(today());

const mealLabel = computed(() => MEAL_LABELS[mealType.value] || "午餐");

/** 没带 meal 参数时按当前时间推断，与记录页口径一致 */
function guessMealType() {
  const h = new Date().getHours();
  if (h < 10) return 1;
  if (h < 14) return 2;
  if (h < 21) return 3;
  return 4;
}

onLoad((options = {}) => {
  const tab = (options.tab || "").trim();
  if (TABS.some((t) => t.key === tab)) activeTab.value = tab;
  const meal = Number(options.meal);
  mealType.value = MEAL_LABELS[meal] ? meal : guessMealType();
  if (options.date) recordDate.value = options.date;
  loadAll();
});

/**
 * 食物的唯一身份 = 来源表 + 该表内的 id（system/custom 两张表 id 各自独立）。
 * 全页只用这个 key 做去重与选中判断，绝不用 name。
 */
const foodKey = (source, refId) => `${source}:${refId}`;

// ---------------- 数据 ----------------
const favList = ref([]);      // /foods/favorites/detail：收藏行 + 食物数据 + 常用份量
const customList = ref([]);   // /foods/custom
const dailyList = ref([]);    // /foods（系统食物，已剔除自定义）
const dailyPage = ref(1);
const DAILY_SIZE = 50;
const categories = ref(["全部"]);
const curCategory = ref("全部");
// 分类展示顺序：先按项目主分类，再补其余
const CATEGORY_ORDER = ["主食", "肉蛋", "水产", "蔬菜", "水果", "豆奶", "饮料", "坚果", "零食"];

const keyword = ref("");
const appliedKeyword = ref("");
let searchTimer = null;

const loadingMore = ref(false);
const adding = ref(false);
// 上一页实际返回的条数：/foods 的 total 把自定义食物也算进去了，不能用它判断是否还有下一页
const dailyLastCount = ref(0);
let loaded = false;

/** 已选食物：key -> { key, source, ref_id, name, amount_g, kcal }。
 *  跨 Tab / 搜索 / 切换分类都不会清空。 */
const selected = ref({});

const selectedList = computed(() => Object.values(selected.value));
const selectedCount = computed(() => selectedList.value.length);
const totalKcal = computed(() =>
  selectedList.value.reduce((t, s) => t + (Number(s.kcal) || 0), 0)
);

// ---------------- 归一化：三个来源统一成同一种卡片数据 ----------------
/** 系统食物 / 自定义食物（/foods、/foods/custom 的 FoodOut） */
function normFood(f) {
  const source = f.is_custom ? "custom" : "system";
  const amount = Number(f.unit_weight_g) || 100;
  return {
    key: foodKey(source, f.id),
    source,
    ref_id: f.id,
    name: f.name,
    category: f.category || "自定义",
    is_custom: !!f.is_custom,
    calories_per_100g: Number(f.calories_per_100g) || 0,
    common_unit: f.common_unit || "克",
    unit_weight_g: amount,
    image: f.image || f.image_url || f.imageUrl || "",
    amount_g: amount,
    kcal: Math.round(((Number(f.calories_per_100g) || 0) * amount) / 100),
    favorite_id: null,
  };
}

/** 常吃（/foods/favorites/detail）：份量取用户收藏时记下的常用份量 */
function normFav(d) {
  const amount = Number(d.amount_g) || Number(d.unit_weight_g) || 100;
  return {
    key: foodKey(d.source, d.ref_id),
    source: d.source,
    ref_id: d.ref_id,
    name: d.name || "（已删除）",
    category: d.category || "自定义",
    is_custom: d.source === "custom",
    calories_per_100g: Number(d.calories_per_100g) || 0,
    common_unit: d.unit_name || d.common_unit || "克",
    unit_weight_g: Number(d.unit_weight_g) || amount,
    image: "",
    amount_g: amount,
    kcal: Number(d.kcal) || Math.round(((Number(d.calories_per_100g) || 0) * amount) / 100),
    favorite_id: d.favorite_id,
    missing: !!d.missing,
  };
}

/** 份量文案：1个 · 50g；单位是克时只显示克数 */
function servingText(item) {
  const grams = Math.round(item.amount_g);
  const unit = item.common_unit || "克";
  if (unit === "克" || unit === "g") return `${grams}g`;
  return `1${unit} · ${grams}g`;
}

/** 按 Tab 组装展示文案：日常看每 100g，常吃/自定义看这一份 */
function decorate(item, tab) {
  const per100 = Math.round(item.calories_per_100g);
  if (tab === "daily") {
    const unit = item.common_unit || "克";
    const per = unit === "克" ? `100g` : `1${unit}约${Math.round(item.unit_weight_g)}g`;
    return {
      ...item,
      sub: `${item.category} · ${per}`,
      kcalText: `${per100} 千卡/100g`,
    };
  }
  return {
    ...item,
    sub: servingText(item),
    kcalText: `${item.kcal} 千卡`,
  };
}

const favCards = computed(() => favList.value.map((d) => decorate(normFav(d), "favorite")));
const customCards = computed(() => customList.value.map((f) => decorate(normFood(f), "custom")));
const dailyCards = computed(() => dailyList.value.map((f) => decorate(normFood(f), "daily")));

const visibleList = computed(() => {
  let base;
  if (activeTab.value === "favorite") base = favCards.value;
  else if (activeTab.value === "daily") base = dailyCards.value;
  else base = customCards.value;
  const kw = appliedKeyword.value.trim().toLowerCase();
  if (!kw) return base;
  return base.filter((x) => (x.name || "").toLowerCase().includes(kw));
});

const hasMore = computed(() => dailyLastCount.value >= DAILY_SIZE);

const emptyTitle = computed(() => {
  if (appliedKeyword.value.trim()) return "没找到这个食物";
  if (activeTab.value === "favorite") return "还没有常吃食物";
  if (activeTab.value === "custom") return "还没有自定义食物";
  return "这里还没有食物";
});
const emptySub = computed(() => {
  if (appliedKeyword.value.trim()) return "换个名字试试，或到自定义里自己加一个";
  if (activeTab.value === "favorite") return "在「日常」或「自定义」点 ★ 就能加进来";
  if (activeTab.value === "custom") return "点上面的 + 建一个你常吃的东西";
  return "换个分类看看";
});

// ---------------- 加载 ----------------
async function loadFavorites() {
  try {
    favList.value = (await foodApi.favoriteDetails()) || [];
    return;
  } catch (e) {
    // 后端还没部署详情接口（404）时走下面的旧接口兜底，其它错误直接空列表
    if (!/Not Found|404/i.test(String((e && e.message) || ""))) {
      favList.value = [];
      return;
    }
  }
  try {
    // 旧接口只有收藏行本身：没有分类与营养素，但名称/常用份量/热量都在，展示够用
    const raw = (await foodApi.favorites()) || [];
    favList.value = raw.map((f) => {
      const amount = Number(f.amount_g) || Number(f.unit_weight_g) || 100;
      return {
        favorite_id: f.id,
        source: f.source,
        ref_id: f.ref_id,
        name: f.name,
        category: f.source === "custom" ? "自定义" : "",
        is_custom: f.source === "custom",
        calories_per_100g: Number(f.calories_per_100g) || 0,
        protein: 0,
        fat: 0,
        carbs: 0,
        common_unit: f.unit_name || "克",
        unit_weight_g: Number(f.unit_weight_g) || amount,
        unit_sizes: [],
        amount_g: amount,
        unit_name: f.unit_name || "克",
        unit_weight_fav: Number(f.unit_weight_g) || amount,
        use_count: Number(f.use_count) || 0,
        kcal: Math.round(((Number(f.calories_per_100g) || 0) * amount) / 100),
        missing: false,
      };
    });
  } catch (e) {
    favList.value = [];
  }
}

async function loadCustom() {
  try {
    customList.value = (await foodApi.listCustom()) || [];
  } catch (e) {
    customList.value = [];
  }
}

async function loadDaily(page = 1, append = false) {
  try {
    const res = await foodApi.search({
      keyword: appliedKeyword.value.trim(),
      category: curCategory.value === "全部" ? "" : curCategory.value,
      page,
      size: DAILY_SIZE,
    });
    const raw = (res && res.items) || [];
    // /foods 会把自定义食物一起返回，日常 Tab 只留系统食物
    const items = raw.filter((f) => !f.is_custom);
    dailyList.value = append ? dailyList.value.concat(items) : items;
    dailyLastCount.value = raw.length;
    dailyPage.value = page;
  } catch (e) {
    dailyLastCount.value = 0;
    if (!append) dailyList.value = [];
  }
}

async function loadCategories() {
  try {
    const raw = (await foodApi.categories()) || [];
    const list = raw.filter(Boolean);
    const weight = (c) => {
      const i = CATEGORY_ORDER.indexOf(c);
      return i < 0 ? CATEGORY_ORDER.length : i;
    };
    categories.value = ["全部", ...list.slice().sort((a, b) => weight(a) - weight(b))];
  } catch (e) {
    categories.value = ["全部"];
  }
}

async function loadAll() {
  try {
    await user.ensureLogin();
    await Promise.all([loadFavorites(), loadCustom(), loadDaily(1), loadCategories()]);
    loaded = true;
  } catch (e) {
    /* 登录/加载失败由请求层提示，页面保持空态即可 */
  }
}

// 从「创建自定义食物」返回时刷新列表，已选状态不动
onShow(() => {
  if (!loaded) return; // 首次进入由 onLoad 的 loadAll 负责
  loadFavorites();
  loadCustom();
});

function loadMoreDaily() {
  if (loadingMore.value || !hasMore.value) return;
  loadingMore.value = true;
  loadDaily(dailyPage.value + 1, true).finally(() => {
    loadingMore.value = false;
  });
}

// ---------------- 交互 ----------------
function switchTab(key) {
  if (activeTab.value === key) return;
  activeTab.value = key;
  // 只切视图：selectedFoods 不动，搜索词也保留（切到日常时按当前关键词重新拉一次）
  if (key === "daily") loadDaily(1);
}

function pickCategory(c) {
  if (curCategory.value === c) return;
  curCategory.value = c;
  loadDaily(1); // 只过滤列表，不动 selected
}

function onSearchInput() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(applySearch, 300);
}

function applySearch() {
  clearTimeout(searchTimer);
  appliedKeyword.value = keyword.value || "";
  // 日常走后端检索（支持拼音首字母），常吃/自定义本地过滤
  if (activeTab.value === "daily") loadDaily(1);
}

function clearSearch() {
  keyword.value = "";
  appliedKeyword.value = "";
  if (activeTab.value === "daily") loadDaily(1);
}

/** 收藏状态全局一份：常吃列表派生，所以三个 Tab 天然同步 */
const favMap = computed(() => {
  const m = {};
  favList.value.forEach((d) => {
    m[foodKey(d.source, d.ref_id)] = d.favorite_id;
  });
  return m;
});

function isFav(key) {
  return favMap.value[key] != null;
}

function toggleSelect(f) {
  if (selected.value[f.key]) {
    const next = { ...selected.value };
    delete next[f.key];
    selected.value = next;
    return;
  }
  selected.value = {
    ...selected.value,
    [f.key]: {
      key: f.key,
      source: f.source,
      ref_id: f.ref_id,
      name: f.name,
      amount_g: f.amount_g,
      kcal: f.kcal,
    },
  };
}

/** ★ 收藏 / 取消收藏：与「本次是否加入这一餐」完全独立 */
async function toggleFavorite(f) {
  try {
    const favId = favMap.value[f.key];
    if (favId != null) {
      await foodApi.delFavorite(favId);
      uni.showToast({ title: "已从常吃移除", icon: "none" });
    } else {
      await foodApi.addFavorite({
        source: f.source,
        ref_id: f.ref_id,
        name: f.name,
        // 记「一份」而不是 100g：收藏后一键记录要落一整碗，不能写死成 100g
        amount_g: Number(f.unit_weight_g) || 100,
        calories_per_100g: Number(f.calories_per_100g) || 0,
        unit_name: f.common_unit || "克",
        unit_weight_g: Number(f.unit_weight_g) || 100,
      });
      uni.showToast({ title: "已加入常吃", icon: "none" });
    }
    await loadFavorites();
  } catch (e) {
    /* 失败原因由请求层统一提示 */
  }
}

function goCreate() {
  uni.navigateTo({ url: "/pages/record/food-custom?from=select" });
}

/** 一次性把选中的食物记进当前餐次 */
async function addSelected() {
  const items = selectedList.value.map((s) => ({
    food_id: s.ref_id,
    food_source: s.source,
    amount_g: Number(s.amount_g) || 100,
    title: s.name,
  }));
  if (!items.length || adding.value) return;
  adding.value = true;
  const payload = {
    record_date: recordDate.value,
    meal_type: mealType.value,
    items,
  };
  try {
    await recordApi.addMealBatch(payload);
  } catch (err) {
    // 后端还没部署批量接口时退回逐条提交（同样只提示一次、只跳一次页）
    if (/Not Found|404/i.test(String((err && err.message) || ""))) {
      try {
        await Promise.all(
          items.map((it) =>
            recordApi.addMeal({
              record_date: payload.record_date,
              meal_type: payload.meal_type,
              food_id: it.food_id,
              food_source: it.food_source,
              amount_g: it.amount_g,
              title: it.title,
            })
          )
        );
      } catch (e2) {
        adding.value = false;
        return;
      }
    } else {
      adding.value = false;
      return;
    }
  }
  const n = items.length;
  selected.value = {};
  adding.value = false;
  // 先回记录页（onShow 会刷新当天汇总 / 常吃频率），再提示一次
  uni.navigateBack({ delta: 1 });
  setTimeout(() => {
    uni.showToast({ title: `已添加 ${n} 种到${mealLabel.value}`, icon: "success" });
  }, 300);
}
</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  padding: 24rpx var(--pad-x) calc(200rpx + env(safe-area-inset-bottom));
  background: var(--bg);
  box-sizing: border-box;
}

/* 数字统一等宽，避免热量/数量跳动 */
.num {
  font-variant-numeric: tabular-nums;
}

/* ============ Tab：浅灰槽 + 白色激活项 + 绿色文字 ============ */
.ftabs {
  display: flex;
  gap: 6rpx;
  padding: 6rpx;
  background: var(--surface-2);
  border-radius: var(--r-md);
}
.ftab {
  flex: 1;
  min-width: 0;
  text-align: center;
  padding: 16rpx 0;
  font-size: 27rpx;
  font-weight: 600;
  color: var(--ink-3);
  border-radius: 16rpx;
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--surface);
    color: var(--brand-600);
    font-weight: 700;
    box-shadow: 0 2rpx 6rpx var(--color-text-alpha-0-05);
  }
}

/* ============ 搜索 ============ */
.search {
  display: flex;
  align-items: center;
  gap: 12rpx;
  height: 80rpx;
  margin-top: 20rpx;
  padding: 0 22rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: var(--r-md);
}
.search-input {
  flex: 1;
  min-width: 0;
  height: 100%;
  font-size: 27rpx;
  color: var(--ink-2);
}
.search-ph {
  color: var(--ink-3);
}
.search-clear {
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  background: var(--surface-2);
  color: var(--ink-3);
  font-size: 30rpx;
  line-height: 40rpx;
  text-align: center;
  flex: none;
}

/* ============ 日常分类：横向滚动不换行 ============ */
.cats {
  width: 100%;
  margin-top: 16rpx;
  white-space: nowrap;
}
.cats-inner {
  display: inline-flex;
  gap: 12rpx;
  padding: 4rpx 0;
}
.cat {
  flex: none;
  padding: 10rpx 26rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-3);
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: var(--r-pill);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--brand-tint);
    border-color: var(--brand-400);
    color: var(--brand-600);
  }
}

/* ============ 创建自定义食物入口 ============ */
.ce {
  display: flex;
  align-items: center;
  gap: 18rpx;
  margin-top: 20rpx;
  padding: 24rpx 26rpx;
  background: var(--surface);
  border: 1rpx dashed var(--surface-3);
  border-radius: var(--r-md);
}
.ce-plus {
  width: 56rpx;
  height: 56rpx;
  border-radius: 18rpx;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.ce-copy {
  flex: 1;
  min-width: 0;
}
.ce-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.ce-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}

/* ============ 食物列表 ============ */
.list {
  margin-top: 20rpx;
}
.row {
  display: flex;
  align-items: center;
  gap: 20rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
  background: var(--surface-2);
  border: 1rpx solid transparent;
  border-radius: 24rpx;
  transition: background var(--d-fast) var(--e-out), border-color var(--d-fast) var(--e-out);
  &.sel {
    background: var(--surface-2);
    border-color: var(--brand-400);
  }
}
.row-img {
  width: 88rpx;
  height: 88rpx;
  border-radius: 22rpx;
  flex: none;
  display: block;
  background: var(--surface-2);
}
.row-img.ph {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface-2);
}
.row-img.ph.ph-custom {
  background: var(--warn-tint);
}
.row-main {
  flex: 1;
  min-width: 0;
}
.row-name-wrap {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.row-name {
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.row-star {
  flex: none;
  width: 52rpx;
  height: 52rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.55;
  &.on {
    opacity: 1;
  }
}
.row-sub {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: var(--ink-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.row-right {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10rpx;
}
.row-kcal {
  font-size: 25rpx;
  font-weight: 700;
  color: var(--ink-2);
  font-variant-numeric: tabular-nums;
}
/* + / ✓：本次是否加入当前餐次，与右上角 ★ 收藏互不干扰 */
.row-add {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  transition: background var(--d-fast) var(--e-out);
  &.on {
    background: var(--brand-600);
  }
}

.more {
  padding: 24rpx 0;
  text-align: center;
  font-size: 24rpx;
  color: var(--brand-600);
  font-weight: 600;
}

.empty {
  padding: 80rpx 0;
  text-align: center;
}
.empty-t {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-3);
}
.empty-s {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  color: var(--ink-3);
}

/* ============ 底部固定操作栏 ============ */
.bar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 40;
  display: flex;
  align-items: center;
  gap: 24rpx;
  padding: 18rpx var(--pad-x);
  padding-bottom: calc(18rpx + env(safe-area-inset-bottom));
  background: var(--surface);
  border-top: 1rpx solid var(--line);
  box-shadow: 0 -8rpx 24rpx var(--color-text-alpha-0-06);
}
.bar-sum {
  flex: 1;
  min-width: 0;
}
.bs-l {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
}
.bs-v {
  display: block;
  margin-top: 4rpx;
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink-2);
  font-variant-numeric: tabular-nums;
}
.bs-meal {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.bar-btn {
  flex: none;
  min-width: 280rpx;
  height: 88rpx;
  padding: 0 32rpx;
  border-radius: var(--r-md);
  background: var(--brand-600);
  color: var(--on-brand);
  font-size: 30rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.88;
  }
  &.off {
    background: var(--surface-3);
  }
}
</style>
