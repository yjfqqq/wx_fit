/**
 * 微信运动步数同步
 *
 * 流程（一次完成，不要拆开）：
 *   wx.login 拿 code（后端用它换 session_key）
 *   → wx.getWeRunData 拿加密步数（需 scope.werun 授权）
 *   → 连同 code 一起交给后端解密入库
 *
 * 注意：code 和密文必须来自同一会话，先 login 再 getWeRunData。
 */
import { recordApi } from "@/api";

const AUTO_SYNC_PAUSED_KEY = "fit_werun_auto_sync_paused";

/** 清除全部记录后暂停静默同步，避免用户回首页时步数被立即重新导入。 */
export function pauseWerunAutoSync() {
  uni.setStorageSync(AUTO_SYNC_PAUSED_KEY, true);
}

export function isWerunAutoSyncEnabled() {
  return uni.getStorageSync(AUTO_SYNC_PAUSED_KEY) !== true;
}

/** 用户主动点同步后恢复后续的静默同步。 */
export function resumeWerunAutoSync() {
  uni.removeStorageSync(AUTO_SYNC_PAUSED_KEY);
}

/** 是否已授权 scope.werun（查询失败视为未授权） */
export function hasWerunAuth() {
  return new Promise((resolve) => {
    wx.getSetting({
      success: (s) => resolve(!!(s.authSetting && s.authSetting["scope.werun"])),
      fail: () => resolve(false),
    });
  });
}

/** 未授权时弹授权窗；用户拒绝时 reject */
function ensureWerunAuth() {
  return new Promise((resolve, reject) => {
    wx.authorize({
      scope: "scope.werun",
      success: () => resolve(),
      fail: () => reject(new Error("未授权微信运动，无法读取步数")),
    });
  });
}

/**
 * 同步步数并入库，返回后端写入的天数列表 [{record_date, steps}]。
 * @param {boolean} interactive true=未授权时弹授权窗；false=未授权直接静默失败
 */
export function syncWeRunSteps(interactive = true) {
  return new Promise((resolve, reject) => {
    if (typeof wx === "undefined" || !wx.getWeRunData) {
      reject(new Error("当前环境不支持微信运动"));
      return;
    }

    hasWerunAuth()
      .then((ok) => {
        if (ok) return null;
        if (!interactive) throw new Error("未授权微信运动");
        return ensureWerunAuth();
      })
      .then(
        () =>
          new Promise((resolve2, reject2) => {
            wx.login({
              success: (lr) => {
                if (!lr.code) {
                  reject2(new Error("微信登录失败，拿不到 code"));
                  return;
                }
                wx.getWeRunData({
                  success: (res) => {
                    recordApi
                      .syncSteps({
                        code: lr.code,
                        encrypted_data: res.encryptedData,
                        iv: res.iv,
                      })
                      .then(resolve2, reject2);
                  },
                  fail: (err) =>
                    reject2(
                      Object.assign(new Error((err && err.errMsg) || "获取微信步数失败"), {
                        raw: err,
                      })
                    ),
                });
              },
              fail: () => reject2(new Error("微信登录失败")),
            });
          })
      )
      .then(resolve, reject);
  });
}
