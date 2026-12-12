// 自定义 tabBar（pages.json 里 tabBar.custom = true）的选中态与显隐同步。
//
// 为什么需要它：原生 tabBar 由客户端自己记住选中项，而自定义 tabBar 是一个
// 普通组件实例、每个 tab 页各有一份，切页后新页面的那份不会自动知道当前是第几个，
// 所以每个 tab 页都要在 onShow 里把选中态推进去。
// 同时借助 getApp() 接力记录「上一个 tab 下标」，让跨页切换也能播放完整丝滑的滑块过渡动效。
const TAB_INDEX = {
  "pages/index/index": 0,
  "pages/record/record": 1,
  "pages/ai/assistant": 2,
  "pages/profile/profile": 3,
};

function currentTabBar() {
  if (typeof getCurrentPages !== "function") return null;
  const pages = getCurrentPages();
  const cur = pages[pages.length - 1];
  if (!cur || typeof cur.getTabBar !== "function") return null;
  return cur.getTabBar();
}

function getSharedApp() {
  try {
    return typeof getApp === "function" ? getApp() : null;
  } catch (e) {
    return null;
  }
}

/** 在 tab 页的 onShow 里调用，传入自己的路由（"pages/index/index"） */
export function syncTabBar(route) {
  const selected = TAB_INDEX[route];
  if (selected == null) return;
  const bar = currentTabBar();
  if (!bar) return;

  const app = getSharedApp();
  const from =
    app && typeof app.__tbFrom === "number"
      ? app.__tbFrom
      : app && typeof app.__tbLast === "number"
        ? app.__tbLast
        : null;

  if (app) {
    app.__tbFrom = null;
    app.__tbLast = selected;
  }

  if (typeof bar.syncSelected === "function") {
    bar.syncSelected(selected, from);
    return;
  }
  if (bar.data && bar.data.selected !== selected) {
    bar.setData({ selected });
  }
}

/**
 * 弹层等全屏浮层打开时把 tabBar 藏起来。
 * 注意 custom tabBar 时 uni.hideTabBar() 是无效的——原生 tabBar 已经不存在了，
 * 必须直接操作组件数据，让它自己播下滑动画。
 */
export function setTabBarHidden(hidden) {
  const bar = currentTabBar();
  if (!bar || !bar.data || bar.data.hidden === hidden) return;
  bar.setData({ hidden });
}
