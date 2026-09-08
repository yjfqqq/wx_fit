/**
 * 补记跳转：带日期 / 记录类型跳到「记录」页。
 *
 * 记录页是 tabBar 页面，uni.navigateTo 不支持跳 tabBar，
 * 所以用「写本地缓存 + switchTab」的方式传参，
 * 记录页 onShow 里读一次就清掉，避免下次进来日期还停在历史某天。
 */

const KEY = "fit_record_intent";

// 记录页 tab 顺序：0 体重 / 1 饮食 / 2 运动
export const RECORD_TAB = { weight: 0, food: 1, exercise: 2 };

/**
 * @param {string} date YYYY-MM-DD，补记的目标日期
 * @param {number} tab  0 体重 / 1 饮食 / 2 运动
 */
export function openRecord(date, tab = RECORD_TAB.weight) {
  try {
    uni.setStorageSync(KEY, JSON.stringify({ date, tab }));
  } catch (e) {
    /* 缓存写失败不影响跳转 */
  }
  uni.switchTab({ url: "/pages/record/record" });
}

/** 读取并立即清除待处理的补记意图 */
export function consumeIntent() {
  try {
    const raw = uni.getStorageSync(KEY);
    if (!raw) return null;
    uni.removeStorageSync(KEY);
    const data = typeof raw === "string" ? JSON.parse(raw) : raw;
    return data && data.date ? data : null;
  } catch (e) {
    return null;
  }
}
