// 自定义 tabBar（微信小程序 custom: true）。
// 这里必须是原生 Component，uni-app 会把整个 custom-tab-bar 目录原样拷贝到产物，
// 所以不要在这个目录里写 Vue 语法。
// 选中效果：图标放大 + 图标/文字变青绿（样式见 index.wxss）。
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
    pagePath: "/pages/trend/trend",
    text: "趋势",
    icon: "/static/tabbar/tab_trend_gray.png",
    iconActive: "/static/tabbar/tab_trend_brand.png",
  },
  {
    pagePath: "/pages/profile/profile",
    text: "我的",
    icon: "/static/tabbar/tab_profile_gray.png",
    iconActive: "/static/tabbar/tab_profile_brand.png",
  },
];

Component({
  data: {
    selected: 0,
    hidden: false,
    list: LIST,
  },
  methods: {
    onTap(e) {
      const index = Number(e.currentTarget.dataset.index);
      const item = LIST[index];
      if (!item || index === this.data.selected) return;
      this.setData({ selected: index });
      wx.switchTab({ url: item.pagePath });
    },
  },
});
