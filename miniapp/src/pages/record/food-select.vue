<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="选择食物" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- ============ 固定头：Tab + 搜索 + 分类（滚动时钉在顶部） ============ -->
    <view class="head-fix">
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
        :placeholder="activeTab === 'daily' ? '搜索食物、别名或拼音' : '搜索食物'"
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
    </view>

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
        hover-class="row-hover"
        :hover-stay-time="100"
        @click="onRowTap(f)"
      >
        <!-- 图片：优先真实/本地高频缩略图，无图时按食物分类展示专属图标与底色 -->
        <image v-if="f.image" :src="f.image" class="row-img row-img-photo" mode="aspectFill" lazy-load />
        <view v-else class="row-img ph" :style="{ background: f.placeholder.bg }">
          <AppIcon :name="f.placeholder.icon" size="42" :color="f.placeholder.color" />
        </view>

        <view class="row-main">
          <view class="row-title-line">
            <text class="row-name ellipsis">{{ f.name }}</text>
            <text v-if="f.sub" class="row-cat">{{ f.sub }}</text>
          </view>
          <view class="row-meta-line">
            <text class="row-kcal-num num">{{ f.kcalPer100 }}</text>
            <text class="row-kcal-unit">千卡/100g</text>
            <text v-if="selected[f.key]" class="row-picked num">已选 {{ selected[f.key].amount_g }}g</text>
          </view>
        </view>

        <view class="row-actions">
          <!-- 收藏与选择完全独立：点星星只切收藏，stopPropagation 阻止冒泡到整行 -->
          <view
            class="row-star hit"
            :class="{ on: isFav(f.key) }"
            :aria-label="isFav(f.key) ? '取消常吃' : '加入常吃'"
            @click.stop="toggleFavorite(f)"
          >
            <AppIcon name="star" size="34" :variant="isFav(f.key) ? 'amber' : 'default'" />
          </view>
          <view class="row-add" :class="{ on: !!selected[f.key] }">
            <AppIcon v-if="selected[f.key]" name="check" size="26" variant="white" />
            <AppIcon v-else name="plus" size="28" variant="brand" />
          </view>
        </view>
      </view>

      <!-- 日常库较大，分页加载；点一下续接下一页 -->
      <view v-if="activeTab === 'daily' && hasMore" class="more" @click="loadMoreDaily">
        <text>{{ loadingMore ? "加载中…" : "加载更多" }}</text>
      </view>

      <view v-if="activeTab === 'daily' && loadingDaily" class="empty">
        <text class="empty-s">加载中…</text>
      </view>
      <view v-else-if="!visibleList.length" class="empty">
        <text class="empty-t">{{ emptyTitle }}</text>
        <text class="empty-s">{{ emptySub }}</text>
      </view>
    </view>
  </view>

  <!-- ============ 底部固定操作栏（份量弹层打开时隐藏） ============ -->
  <view class="bar" v-show="!portionSheet">
    <view class="bar-sum">
      <view class="bs-top">
        <text class="bs-l">已选 {{ selectedCount }} 种</text>
        <text class="bs-meal">加入{{ mealLabel }}</text>
      </view>
      <view class="bs-val-row">
        <text class="bs-prefix">预计</text>
        <text class="bs-num num" :class="{ on: selectedCount > 0 }">{{ totalKcal }}</text>
        <text class="bs-unit">千卡</text>
      </view>
    </view>
    <view class="bar-btn" :class="{ off: !selectedCount }" @click="addSelected">
      <text>{{ adding ? "添加中…" : selectedCount ? `添加 ${selectedCount} 种` : "添加" }}</text>
    </view>
  </view>

  <!-- ============ 份量弹层：先填克数再加入（数字键盘 + 份/克切换） ============ -->
  <view v-if="portionSheet" class="pm-mask" @click="closePortion" @touchmove.stop.prevent="pmNoop">
    <view class="pm-panel" @click.stop>
      <view class="pm-handle" />
      <view class="pm-head">
        <view class="pm-head-ph" />
        <text class="pm-title ellipsis">{{ portionSheet.f.name }}</text>
        <view class="pm-close hit" aria-label="关闭" @click="closePortion"><text>×</text></view>
      </view>

      <view class="pm-nutri">
        <view class="pn-item">
          <text class="pn-b num">{{ Math.round(portionSheet.f.calories_per_100g) }} 千卡</text>
          <text class="pn-s">100 克</text>
        </view>
        <view class="pn-item">
          <text class="pn-b num">{{ portionSheet.f.carbs100 }} 克</text>
          <text class="pn-s">碳水</text>
        </view>
        <view class="pn-item">
          <text class="pn-b num">{{ portionSheet.f.protein100 }} 克</text>
          <text class="pn-s">蛋白质</text>
        </view>
        <view class="pn-item">
          <text class="pn-b num">{{ portionSheet.f.fat100 }} 克</text>
          <text class="pn-s">脂肪</text>
        </view>
      </view>

      <view class="pm-input">
        <view class="pm-num-wrap">
          <view class="pm-num-row">
            <text class="pm-num num">{{ portionQty || 0 }}</text>
            <view class="pm-caret" />
          </view>
          <view class="pm-underline" />
        </view>
        <view class="pm-units">
          <text
            v-for="o in portionSheet.options"
            :key="o.key"
            class="pm-unit"
            :class="{ on: portionUnitKey === o.key }"
            @click="switchUnit(o.key)"
          >{{ o.label }}</text>
        </view>
        <text class="pm-kcal num">≈ {{ portionKcal }} 千卡</text>
      </view>

      <view class="pm-btn" :class="{ off: !(Number(portionQty) > 0) }" @click="confirmPortion">
        <text>确定</text>
      </view>

      <view class="pm-pad">
        <view v-for="k in PAD_KEYS" :key="k" class="pm-key" hover-class="pm-key-hover" @click="padKey(k)">
          <text class="pm-key-t" :class="{ del: k === 'del' }">{{ k === "del" ? "⌫" : k }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad, onShow, onUnload } from "@dcloudio/uni-app";
import { foodApi, recordApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import { GRAM_KEY, unitOptionsOf, quantityAfterSwitch, totalGramsOf } from "@/utils/portion-unit";
import { resolveFoodImage, resolveFoodPlaceholder } from "@/utils/food-thumbnail";
import { setTabBarHidden } from "@/utils/tabbar";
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
const loadingDaily = ref(false);
const adding = ref(false);
// 只统计系统食物，避免自定义条目撑满最后一页。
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
  const category = f.category || "自定义";
  return {
    key: foodKey(source, f.id),
    source,
    ref_id: f.id,
    name: f.name,
    category,
    is_custom: !!f.is_custom,
    calories_per_100g: Number(f.calories_per_100g) || 0,
    carbs100: Number(f.carbs) || 0,
    protein100: Number(f.protein) || 0,
    fat100: Number(f.fat) || 0,
    common_unit: f.common_unit || "克",
    unit_weight_g: amount,
    unit_sizes: Array.isArray(f.unit_sizes) ? f.unit_sizes : [],
    image: resolveFoodImage(f, source),
    placeholder: resolveFoodPlaceholder(category, !!f.is_custom),
    amount_g: amount,
    kcal: Math.round(((Number(f.calories_per_100g) || 0) * amount) / 100),
    favorite_id: null,
  };
}

/** 常吃（/foods/favorites/detail）：份量取用户收藏时记下的常用份量 */
function normFav(d) {
  const amount = Number(d.amount_g) || Number(d.unit_weight_g) || 100;
  const category = d.category || "自定义";
  return {
    key: foodKey(d.source, d.ref_id),
    source: d.source,
    ref_id: d.ref_id,
    name: d.name || "（已删除）",
    category,
    is_custom: d.source === "custom",
    calories_per_100g: Number(d.calories_per_100g) || 0,
    carbs100: Number(d.carbs) || 0,
    protein100: Number(d.protein) || 0,
    fat100: Number(d.fat) || 0,
    common_unit: d.unit_name || d.common_unit || "克",
    unit_weight_g: Number(d.unit_weight_g) || amount,
    unit_sizes: Array.isArray(d.unit_sizes) ? d.unit_sizes : [],
    image: resolveFoodImage(d, d.source),
    placeholder: resolveFoodPlaceholder(category, d.source === "custom"),
    amount_g: amount,
    kcal: Number(d.kcal) || Math.round(((Number(d.calories_per_100g) || 0) * amount) / 100),
    favorite_id: d.favorite_id,
    missing: !!d.missing,
  };
}

/** 组装展示文案：三个 tab 统一「千卡/100g」口径，行几何完全一致（星标/热量对齐） */
function decorate(item) {
  const per100 = Math.round(item.calories_per_100g);
  return {
    ...item,
    sub: item.category,
    kcalPer100: per100,
    kcalText: `${per100} 千卡/100g`,
  };
}

const favCards = computed(() => favList.value.map((d) => decorate(normFav(d))));
const customCards = computed(() => customList.value.map((f) => decorate(normFood(f))));
const dailyCards = computed(() => dailyList.value.map((f) => decorate(normFood(f))));

const visibleList = computed(() => {
  let base;
  if (activeTab.value === "favorite") base = favCards.value;
  else if (activeTab.value === "daily") base = dailyCards.value;
  else base = customCards.value;
  const kw = appliedKeyword.value.trim().toLowerCase();
  // 日常由服务端匹配别名和拼音，再按中文名称过滤会丢掉这些结果。
  if (activeTab.value === "daily" || !kw) return base;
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

// 快速切换分类或连续搜索时，只接收最后一次请求。
let dailyRequest = 0;
async function loadDaily(page = 1, append = false) {
  const request = ++dailyRequest;
  if (!append) {
    loadingDaily.value = true;
    dailyList.value = [];
    dailyLastCount.value = 0;
  }
  try {
    const res = await foodApi.search({
      keyword: appliedKeyword.value.trim(),
      category: curCategory.value === "全部" ? "" : curCategory.value,
      page,
      size: DAILY_SIZE,
    });
    if (request !== dailyRequest) return;
    const raw = (res && res.items) || [];
    // /foods 会把自定义食物一起返回，日常 Tab 只留系统食物
    const items = raw.filter((f) => !f.is_custom);
    dailyList.value = append ? dailyList.value.concat(items) : items;
    dailyLastCount.value = items.length;
    dailyPage.value = page;
  } catch (e) {
    if (request === dailyRequest) dailyLastCount.value = 0;
  } finally {
    if (request === dailyRequest) loadingDaily.value = false;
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

onUnload(() => {
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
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

// ---------------- 份量弹层：先填克数再加入 ----------------
const PAD_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "del"];
const portionSheet = ref(null); // { f, options }
const portionQty = ref("100");
const portionUnitKey = ref(GRAM_KEY);

function pmNoop() {}

function onRowTap(f) {
  // 已选中的再点一下 = 取消；未选中则先弹份量填写
  if (selected.value[f.key]) return toggleSelect(f);
  openPortion(f);
}

function openPortion(f) {
  const isGram = !f.common_unit || f.common_unit === "克" || f.common_unit === "g";
  const options = isGram
    ? [{ key: GRAM_KEY, label: "克", grams: 1 }]
    : unitOptionsOf(f);
  portionSheet.value = { f, options };
  if (options.length > 1) {
    portionUnitKey.value = options[1].key; // 默认 1 份
    portionQty.value = "1";
  } else {
    portionUnitKey.value = GRAM_KEY;
    portionQty.value = String(Math.round(f.unit_weight_g) || 100);
  }
  // 弹层打开时藏起底部 tabBar（非 tab 页没有实例时是安全的空操作）
  setTabBarHidden(true);
}

function closePortion() {
  portionSheet.value = null;
  setTabBarHidden(false);
}

function switchUnit(key) {
  if (key === portionUnitKey.value) return;
  portionQty.value = quantityAfterSwitch({
    options: portionSheet.value.options,
    from: portionUnitKey.value,
    to: key,
    qty: portionQty.value,
    fallbackGrams: portionSheet.value.f.unit_weight_g || 100,
  });
  if (portionQty.value === "") {
    const hit = portionSheet.value.options.find((o) => o.key === key);
    portionQty.value = String(Math.round(Number(hit && hit.grams)) || 100);
  }
  portionUnitKey.value = key;
}

function padKey(k) {
  if (k === "del") {
    portionQty.value = portionQty.value.slice(0, -1);
    return;
  }
  if (k === ".") {
    if (!portionQty.value.includes(".")) portionQty.value = (portionQty.value || "0") + ".";
    return;
  }
  const next = portionQty.value + k;
  const num = Number(next);
  if (!Number.isFinite(num) || num > 5000) return; // 与后端 amount_g 上限一致
  if (next.replace(".", "").length > 6) return;
  portionQty.value = next;
}

const portionGrams = computed(() => {
  if (!portionSheet.value) return 0;
  return totalGramsOf(
    portionSheet.value.options,
    portionUnitKey.value,
    Number(portionQty.value),
    portionSheet.value.f.unit_weight_g || 100
  );
});
const portionKcal = computed(() =>
  Math.round(((portionSheet.value?.f.calories_per_100g || 0) * portionGrams.value) / 100)
);

function confirmPortion() {
  const ps = portionSheet.value;
  if (!ps) return;
  const grams = Math.round(portionGrams.value * 10) / 10;
  if (!(grams > 0)) return uni.showToast({ title: "先填写份量", icon: "none" });
  selected.value = {
    ...selected.value,
    [ps.f.key]: {
      key: ps.f.key,
      source: ps.f.source,
      ref_id: ps.f.ref_id,
      name: ps.f.name,
      amount_g: grams,
      kcal: Math.round((ps.f.calories_per_100g * grams) / 100),
    },
  };
  closePortion();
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
  padding: 0 var(--pad-x) calc(208rpx + env(safe-area-inset-bottom));
  background: var(--bg);
  box-sizing: border-box;
}

/* 固定头：Tab + 搜索 + 分类，滚动时钉在顶部（负 margin 全幅铺底，避免两侧透出） */
.head-fix {
  position: sticky;
  top: 0;
  z-index: 20;
  margin: 0 calc(-1 * var(--pad-x));
  padding: 16rpx var(--pad-x) 18rpx;
  background: var(--bg);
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
  background: var(--line);
  border-radius: 22rpx;
}
.ftab {
  flex: 1;
  min-width: 0;
  text-align: center;
  padding: 14rpx 0;
  font-size: 27rpx;
  font-weight: 600;
  color: var(--ink-2);
  border-radius: 17rpx;
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--surface);
    color: var(--brand-600);
    font-weight: 700;
    box-shadow: 0 4rpx 12rpx var(--color-text-alpha-0-06);
  }
}

/* ============ 搜索 ============ */
.search {
  display: flex;
  align-items: center;
  gap: 14rpx;
  height: 78rpx;
  margin-top: 18rpx;
  padding: 0 24rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 22rpx;
  box-shadow: var(--shadow-card);
}
.search-input {
  flex: 1;
  min-width: 0;
  height: 100%;
  font-size: 27rpx;
  color: var(--ink);
}
.search-ph {
  color: var(--ink-3);
}
.search-clear {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  background: var(--surface-2);
  color: var(--ink-3);
  font-size: 28rpx;
  line-height: 38rpx;
  text-align: center;
  flex: none;
}

/* ============ 日常分类：全宽横向滚动不换行，两侧自然留白不生硬截断 ============ */
.cats {
  width: calc(100% + 2 * var(--pad-x));
  margin: 16rpx calc(-1 * var(--pad-x)) 0;
  white-space: nowrap;
}
.cats-inner {
  display: inline-flex;
  gap: 12rpx;
  padding: 4rpx var(--pad-x);
}
.cat {
  flex: none;
  padding: 10rpx 26rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: var(--r-pill);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--brand-tint);
    border-color: var(--color-primary-alpha-0-3);
    color: var(--brand-600);
    font-weight: 700;
  }
}

/* ============ 创建自定义食物入口 ============ */
.ce {
  display: flex;
  align-items: center;
  gap: 20rpx;
  margin-top: 8rpx;
  margin-bottom: 20rpx;
  padding: 24rpx 26rpx;
  background: var(--surface);
  border: 1rpx dashed var(--brand-300);
  border-radius: 28rpx;
  box-shadow: var(--shadow-card);
  transition: transform var(--d-fast) var(--e-out), opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.88;
    transform: scale(0.99);
  }
}
.ce-plus {
  width: 64rpx;
  height: 64rpx;
  border-radius: 20rpx;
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
  font-size: 29rpx;
  font-weight: 600;
  color: var(--ink);
}
.ce-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}

/* ============ 食物列表：整块白底卡片 + 清晰层次 ============ */
.list {
  margin-top: 6rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 32rpx;
  box-shadow: var(--shadow-card);
  overflow: hidden;
}
.row {
  display: flex;
  align-items: center;
  gap: 22rpx;
  padding: 24rpx 24rpx;
  background: transparent;
  border-bottom: 1rpx solid var(--line);
  transition: background var(--d-fast) var(--e-out);
  &:last-child {
    border-bottom: none;
  }
  &.sel {
    background: transparent;
  }
}
.row-hover {
  background: var(--surface-2);
}
.row-img {
  width: 88rpx;
  height: 88rpx;
  border-radius: 22rpx;
  flex: none;
  display: block;
  box-sizing: border-box;
  background: var(--surface-2);
}
.row-img-photo {
  border: 1rpx solid var(--line);
}
.row-img.ph {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--icon-food-bg);
}
.row-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}
.row-title-line {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.row-name {
  flex: 0 1 auto;
  min-width: 0;
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.row-cat {
  flex: none;
  font-size: 20rpx;
  font-weight: 500;
  color: var(--ink-3);
  background: var(--surface-2);
  padding: 3rpx 12rpx;
  border-radius: var(--r-pill);
  line-height: 1.3;
}
.row-meta-line {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6rpx;
}
.row-kcal-num {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--ink-2);
  line-height: 1.2;
}
.row-kcal-unit {
  font-size: 22rpx;
  color: var(--ink-3);
  line-height: 1.2;
}
.row-picked {
  margin-left: 8rpx;
  padding: 2rpx 12rpx;
  border-radius: var(--r-pill);
  background: var(--brand-tint);
  color: var(--brand-600);
  font-size: 20rpx;
  font-weight: 600;
  line-height: 1.35;
}
.row-actions {
  flex: none;
  display: flex;
  align-items: center;
  gap: 14rpx;
}
.row-star {
  flex: none;
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.45;
  transition: opacity var(--d-fast) var(--e-out), background var(--d-fast) var(--e-out);
  &.on {
    opacity: 1;
    background: var(--amber-tint);
  }
}
/* + / ✓：本次是否加入当前餐次，与收藏星标水平居中对齐 */
.row-add {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  transition: background var(--d-fast) var(--e-out), transform var(--d-fast) var(--e-out);
  &.on {
    background: var(--brand-600);
    box-shadow: 0 4rpx 12rpx var(--color-primary-alpha-0-26);
  }
}

.more {
  padding: 26rpx 0;
  text-align: center;
  font-size: 25rpx;
  color: var(--brand-600);
  font-weight: 600;
  border-top: 1rpx solid var(--line);
}

.empty {
  padding: 96rpx 32rpx;
  text-align: center;
}
.empty-t {
  display: block;
  font-size: 29rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.empty-s {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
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
  padding: 20rpx var(--pad-x);
  padding-bottom: calc(20rpx + env(safe-area-inset-bottom));
  background: var(--surface);
  border-top: 1rpx solid var(--line);
  box-shadow: 0 -8rpx 28rpx var(--color-text-alpha-0-06);
}
.bar-sum {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4rpx;
}
.bs-top {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.bs-l {
  font-size: 22rpx;
  color: var(--ink-3);
}
.bs-meal {
  font-size: 20rpx;
  font-weight: 600;
  color: var(--brand-600);
  background: var(--brand-tint);
  padding: 2rpx 12rpx;
  border-radius: var(--r-pill);
  line-height: 1.4;
}
.bs-val-row {
  display: flex;
  align-items: baseline;
  gap: 6rpx;
}
.bs-prefix,
.bs-unit {
  font-size: 23rpx;
  color: var(--ink-3);
}
.bs-num {
  font-size: 36rpx;
  font-weight: 800;
  color: var(--ink);
  line-height: 1.15;
  &.on {
    color: var(--brand-600);
  }
}
.bar-btn {
  flex: none;
  min-width: 256rpx;
  height: 88rpx;
  padding: 0 36rpx;
  border-radius: var(--r-pill);
  background: var(--brand-600);
  color: var(--on-brand);
  font-size: 30rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-btn);
  transition: opacity var(--d-fast) var(--e-out), transform var(--d-fast) var(--e-out), background var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.9;
    transform: scale(0.98);
  }
  &.off {
    background: var(--surface-2);
    color: var(--ink-4);
    box-shadow: none;
  }
}

/* ============ 份量弹层：数字键盘 + 份/克切换 ============ */
.pm-mask {
  position: fixed;
  inset: 0;
  z-index: 210;
  background: var(--color-mask);
  display: flex;
  align-items: flex-end;
}
.pm-panel {
  width: 100%;
  background: var(--card);
  border-radius: 40rpx 40rpx 0 0;
  padding: 16rpx 32rpx calc(24rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
}
.pm-handle {
  width: 68rpx;
  height: 8rpx;
  border-radius: var(--r-pill);
  background: var(--line-strong);
  margin: 0 auto 14rpx;
}
.pm-head {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.pm-close {
  width: 64rpx;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 48rpx;
  color: var(--ink-3);
  line-height: 1;
}
.pm-title {
  flex: 1;
  min-width: 0;
  text-align: center;
  font-size: 34rpx;
  font-weight: 700;
  color: var(--ink);
}
.pm-head-ph {
  width: 64rpx;
  flex: none;
}
.pm-nutri {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
  margin-top: 20rpx;
  padding: 20rpx 16rpx;
  background: var(--surface-2);
  border-radius: 24rpx;
}
.pn-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  min-width: 0;
}
.pn-b {
  font-size: 28rpx;
  font-weight: 700;
  color: var(--ink);
  white-space: nowrap;
}
.pn-s {
  font-size: 21rpx;
  color: var(--ink-3);
}
.pm-input {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
  padding: 28rpx 0 24rpx;
}
/* 数字 + 闪烁光标 + 等宽下划线：表明这里可以直接输入 */
.pm-num-wrap {
  display: inline-flex;
  flex-direction: column;
  align-items: stretch;
}
.pm-num-row {
  display: flex;
  align-items: flex-end;
  justify-content: center;
}
.pm-num {
  font-size: 88rpx;
  line-height: 1;
  font-weight: 800;
  color: var(--ink);
  min-height: 96rpx;
}
.pm-caret {
  width: 5rpx;
  height: 76rpx;
  margin-left: 8rpx;
  margin-bottom: 12rpx;
  border-radius: 3rpx;
  background: var(--brand-600);
  animation: pm-blink 1.1s steps(1) infinite;
}
@keyframes pm-blink {
  0%,
  55% {
    opacity: 1;
  }
  56%,
  100% {
    opacity: 0;
  }
}
.pm-underline {
  height: 4rpx;
  border-radius: 2rpx;
  background: var(--ink);
  margin-top: 10rpx;
}
.pm-units {
  display: flex;
  align-items: center;
  gap: 36rpx;
  margin-top: 20rpx;
}
.pm-unit {
  font-size: 30rpx;
  color: var(--ink-3);
  padding-bottom: 6rpx;
  border-bottom: 4rpx solid transparent;
  &.on {
    color: var(--ink);
    font-weight: 700;
    border-bottom-color: var(--brand-600);
  }
}
.pm-kcal {
  font-size: 23rpx;
  color: var(--ink-3);
  min-height: 30rpx;
}
.pm-btn {
  height: 88rpx;
  border-radius: var(--r-pill);
  background: var(--brand-600);
  color: var(--on-brand);
  font-size: 30rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-btn);
  transition: opacity var(--d-fast) var(--e-out), transform var(--d-fast) var(--e-out);
  &.off {
    background: var(--surface-2);
    color: var(--ink-4);
    box-shadow: none;
  }
  &:active {
    opacity: 0.88;
    transform: scale(0.99);
  }
}
.pm-pad {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12rpx;
  margin-top: 20rpx;
}
.pm-key {
  height: 90rpx;
  border-radius: 18rpx;
  background: var(--surface-2);
  display: flex;
  align-items: center;
  justify-content: center;
}
.pm-key-hover {
  background: var(--color-primary-alpha-0-1);
}
.pm-key-t {
  font-size: 36rpx;
  font-weight: 600;
  color: var(--ink);
  &.del {
    font-size: 40rpx;
    color: var(--ink-2);
  }
}
</style>
