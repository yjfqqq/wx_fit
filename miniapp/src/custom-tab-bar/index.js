// 自定义 tabBar（微信小程序 custom: true）。
// 原生 Component，uni-app 会原样拷贝 custom-tab-bar 目录到产物。
// 动效体系：悬浮玻璃岛 + 跨页丝滑流体发光滑块 + 果冻弹跳图标 + 能量波纹微光粒子 + 轻触感反馈。
const LIST = [
  {
    pagePath: "/pages/index/index",
    text: "首页",
    icon: "/static/tabbar/tab_today_gray.png",
    iconActive: "/static/tabbar/tab_today_brand.png",
  },
  {
    pagePath: "/pages/record/record",
    text: "记录",
    icon: "/static/tabbar/tab_record_gray.png",
    iconActive: "/static/tabbar/tab_record_brand.png",
  },
  {
    pagePath: "/pages/ai/assistant",
    text: "助手",
    icon: "/static/tabbar/tab_ai_gray.png",
    iconActive: "/static/tabbar/tab_ai_brand.png",
  },
  {
    pagePath: "/pages/profile/profile",
    text: "我的",
    icon: "/static/tabbar/tab_profile_gray.png",
    iconActive: "/static/tabbar/tab_profile_brand.png",
  },
];

function lightHaptic() {
  try {
    if (typeof wx !== "undefined" && wx.vibrateShort) {
      wx.vibrateShort({ type: "light" });
    }
  } catch (e) {
    /* 部分设备/模拟器不支持，静默忽略 */
  }
}

Component({
  data: {
    selected: 0,
    hidden: false,
    noAnim: true,
    gliding: false,
    burst: false,
    list: LIST,
  },
  lifetimes: {
    detached() {
      if (this._animTimer) clearTimeout(this._animTimer);
      if (this._settleTimer) clearTimeout(this._settleTimer);
    },
  },
  methods: {
    /**
     * 由 utils/tabbar.js 在每个 tab 页 onShow 时调用。
     * 先瞬间停靠到来源 tab，再在下一帧开启弹簧过渡滑向目标 tab，
     * 解决微信小程序每个 tab 页独立实例导致滑块动画丢失的问题。
     */
    syncSelected(targetIndex, fromIndex) {
      if (this._animTimer) clearTimeout(this._animTimer);
      if (this._settleTimer) clearTimeout(this._settleTimer);

      const shouldGlide =
        typeof fromIndex === "number" && fromIndex >= 0 && fromIndex !== targetIndex;

      if (shouldGlide) {
        this.setData({
          selected: fromIndex,
          noAnim: true,
          gliding: false,
          burst: false,
        });
        this._animTimer = setTimeout(() => {
          this.setData({
            noAnim: false,
            selected: targetIndex,
            gliding: true,
            burst: true,
          });
          this._settleTimer = setTimeout(() => {
            this.setData({ gliding: false });
          }, 480);
        }, 24);
      } else {
        this.setData({
          selected: targetIndex,
          noAnim: true,
          gliding: false,
          burst: false,
        });
        this._animTimer = setTimeout(() => {
          this.setData({ noAnim: false });
        }, 24);
      }
    },

    onTap(e) {
      const index = Number(e.currentTarget.dataset.index);
      const item = LIST[index];
      if (!item) return;

      lightHaptic();

      // 重复点击当前 tab：触发一次轻快的果冻回弹与能量波纹
      if (index === this.data.selected) {
        if (this._animTimer) clearTimeout(this._animTimer);
        this.setData({ burst: false });
        this._animTimer = setTimeout(() => {
          this.setData({ burst: true });
        }, 20);
        return;
      }

      // 记录来源下标，交给目标页的 custom-tab-bar 接力播放完整滑动动效
      try {
        const app = typeof getApp === "function" ? getApp() : null;
        if (app) app.__tbFrom = this.data.selected;
      } catch (err) {
        /* 忽略 */
      }

      this.setData({
        noAnim: false,
        selected: index,
        gliding: true,
        burst: true,
      });
      wx.switchTab({ url: item.pagePath });
    },
  },
});
