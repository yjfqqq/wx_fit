// 深色模式 · 单一真值 + 自动跟随系统 + 手动开关 + 持久化。
// 设计令牌全部用 CSS 变量，深色只需在根节点挂 .dark 类重定义令牌，无需两套样式表。
//
// 两条配色通路，缺一不可：
//   1) 原生层（导航栏 / tabBar / 窗口底色）—— 由 app.json + theme.json 静态给出，
//      页面创建首帧就正确，不会闪色。跟随系统时完全不用 JS 干预。
//   2) WebView 层（页面内容）—— 由 .dark 类重定义 CSS 变量。
// 只有「用户手动指定且跟系统不一致」时才用运行时 API 覆盖原生层。
import { ref } from "vue";

const STORAGE_KEY = "fit_theme";

function rawSystemTheme() {
  try {
    const info = uni.getSystemInfoSync();
    return info && info.theme === "dark" ? "dark" : "light";
  } catch (e) {
    return "light";
  }
}

function readStored() {
  try {
    return uni.getStorageSync(STORAGE_KEY) || "";
  } catch (e) {
    return "";
  }
}

let stored = readStored();

export const systemTheme = ref(rawSystemTheme());
export const theme = ref(stored || systemTheme.value || "light");

// 用户手动选过 → 一律以用户选择为准，用运行时 API 覆盖 theme.json 的静态值。
// 这里刻意不去跟 systemTheme 做比较：getSystemInfoSync().theme 在部分机型/时机取不到，
// 一旦误判成 light，手动选的 light 就会被当成"跟随系统"而跳过覆盖，
// 结果 theme.json 按系统深色解析，tabBar / 导航栏留在深色。
// 手动值 == 系统值时，覆盖与 theme.json 同色，不会造成跳色。
function needOverride() {
  return !!stored;
}

export function applyTheme() {
  const isDark = theme.value === "dark";

  // H5：根节点挂类
  try {
    if (typeof document !== "undefined" && document.documentElement) {
      const cl = document.documentElement.classList;
      cl.toggle("dark", isDark);
      cl.toggle("light", !isDark);
    }
  } catch (e) {}

  // 跟随系统时 theme.json 已给出正确配色，运行时再设一次反而晚一帧、导致跳色
  if (!needOverride()) return;

  // 微信小程序没有可操作的 DOM classList，页面根节点通过 :class 响应式绑定 theme。
  // 这里负责同步原生导航栏、tabBar 和页面下拉区域的配色。
  try {
    uni.setNavigationBarColor({
      frontColor: isDark ? "#ffffff" : "#000000",
      backgroundColor: isDark ? "#0E1512" : "#F2F7F3",
      fail: () => {},
    });
  } catch (e) {}
  try {
    uni.setTabBarStyle({
      color: isDark ? "#87998F" : "#9AAEA2",
      selectedColor: isDark ? "#4ECB8B" : "#0E9E68",
      backgroundColor: isDark ? "#16211C" : "#FFFFFF",
      borderStyle: isDark ? "black" : "white",
      fail: () => {},
    });
  } catch (e) {}
  try {
    uni.setBackgroundColor({
      backgroundColor: isDark ? "#0E1512" : "#F2F7F3",
      backgroundColorTop: isDark ? "#0E1512" : "#F2F7F3",
      backgroundColorBottom: isDark ? "#0E1512" : "#F2F7F3",
      fail: () => {},
    });
  } catch (e) {}
}

export function setTheme(t) {
  stored = t;
  theme.value = t;
  try {
    uni.setStorageSync(STORAGE_KEY, t);
  } catch (e) {}
  applyTheme();
}

export function initTheme() {
  applyTheme();
  try {
    uni.onThemeChange((res) => {
      const next = res && res.theme === "dark" ? "dark" : "light";
      systemTheme.value = next;
      if (!stored) theme.value = next; // 只有跟随系统的才自动切换
      applyTheme();
    });
  } catch (e) {}
}
