# Fresh Mint v3 配色修改报告

本次仅修改颜色、颜色 Token 与图标取色。验收基线为任务开始时的工作区快照；当时已经存在未提交的前端与后端修改，未将其重置或纳入本次修改。没有调整 API、store、数据结构、业务计算、跳转或交互。

## 1. 修改文件

以下为相对任务开始快照的实际变化（包括新增文件），不包含原先已有但本次未改的文件。

- [miniapp/src/App.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/App.vue)
- [miniapp/src/components/AppIcon.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/components/AppIcon.vue)
- [miniapp/src/components/calendar/DayDetailSheet.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/components/calendar/DayDetailSheet.vue)
- [miniapp/src/components/DietScoreCard.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/components/DietScoreCard.vue)
- [miniapp/src/components/FoodPhotoRecorder.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/components/FoodPhotoRecorder.vue)
- [miniapp/src/custom-tab-bar/index.wxss](C:/Users/admin/Desktop/wx_fit/miniapp/src/custom-tab-bar/index.wxss)
- [miniapp/src/custom-tab-bar/tokens.wxss](C:/Users/admin/Desktop/wx_fit/miniapp/src/custom-tab-bar/tokens.wxss)
- [miniapp/src/pages/index/index.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/index/index.vue)
- [miniapp/src/pages/profile/goal.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/profile/goal.vue)
- [miniapp/src/pages/profile/health.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/profile/health.vue)
- [miniapp/src/pages/profile/info.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/profile/info.vue)
- [miniapp/src/pages/profile/plan.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/profile/plan.vue)
- [miniapp/src/pages/profile/profile.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/profile/profile.vue)
- [miniapp/src/pages/record/food-custom.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/record/food-custom.vue)
- [miniapp/src/pages/record/food-select.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/record/food-select.vue)
- [miniapp/src/pages/record/record.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/record/record.vue)
- [miniapp/src/pages/report/report.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/report/report.vue)
- [miniapp/src/pages/trend/detail.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/trend/detail.vue)
- [miniapp/src/pages/trend/trend.vue](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages/trend/trend.vue)
- [miniapp/src/pages.json](C:/Users/admin/Desktop/wx_fit/miniapp/src/pages.json)
- [miniapp/src/static/icons/arrow-right_default.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/icons/arrow-right_default.png)
- [miniapp/src/static/icons/bolt_default.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/icons/bolt_default.png)
- [miniapp/src/static/icons/calendar-week_brand.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/icons/calendar-week_brand.png)
- [miniapp/src/static/icons/flame_amber.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/icons/flame_amber.png)
- [miniapp/src/static/icons/run_blue.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/icons/run_blue.png)
- [miniapp/src/static/tabbar/tab_profile_brand.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_profile_brand.png)
- [miniapp/src/static/tabbar/tab_profile_gray.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_profile_gray.png)
- [miniapp/src/static/tabbar/tab_record_brand.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_record_brand.png)
- [miniapp/src/static/tabbar/tab_record_gray.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_record_gray.png)
- [miniapp/src/static/tabbar/tab_today_brand.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_today_brand.png)
- [miniapp/src/static/tabbar/tab_today_gray.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_today_gray.png)
- [miniapp/src/static/tabbar/tab_trend_brand.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_trend_brand.png)
- [miniapp/src/static/tabbar/tab_trend_gray.png](C:/Users/admin/Desktop/wx_fit/miniapp/src/static/tabbar/tab_trend_gray.png)
- [miniapp/src/styles/components.css](C:/Users/admin/Desktop/wx_fit/miniapp/src/styles/components.css)
- [miniapp/src/styles/tokens.css](C:/Users/admin/Desktop/wx_fit/miniapp/src/styles/tokens.css)
- [miniapp/src/styles/tokens.js](C:/Users/admin/Desktop/wx_fit/miniapp/src/styles/tokens.js)
- [miniapp/src/uni.scss](C:/Users/admin/Desktop/wx_fit/miniapp/src/uni.scss)
- [miniapp/src/utils/share-card.js](C:/Users/admin/Desktop/wx_fit/miniapp/src/utils/share-card.js)
- [miniapp/scripts/generate-color-tokens.mjs](C:/Users/admin/Desktop/wx_fit/miniapp/scripts/generate-color-tokens.mjs)
- 本报告：docs/fresh-mint-v3-report.md

其中 13 张 PNG 仅替换 RGB，保留尺寸与 alpha 轮廓：8 张底部导航图标、5 张分享图直接加载的图标。AppIcon 图标形状与内嵌 mask 数据未改。

## 2. Token 与统一方式

- 更新已有的 `miniapp/src/styles/tokens.js`：唯一颜色源，提供基础色、品牌色、功能色、营养素、BMI、趋势色，以及透明色和 BMI 显示颜色函数。
- 新增 `miniapp/src/styles/tokens.css`：由共享颜色源生成；App.vue 引入，并兼容现有 `--brand`、`--ink` 等变量名。
- 新增 `miniapp/src/custom-tab-bar/tokens.wxss`：供原生自定义导航组件使用，规避组件作用域依赖。
- 新增 `miniapp/scripts/generate-color-tokens.mjs`：生成 CSS/WXSS、同步 pages.json 原生导航颜色及相关 PNG RGB。
- `page-meta` / `navigation-bar` 保留平台属性要求的字面量值，目前均与 Token 一致。以后修改页面背景时需同步这些原生属性。
- 空间、动效、圆角与阴影尺寸 Token 仍留在 App.vue，数值不变。

## 3. 旧色替换与硬编码统计

统计范围：`miniapp/src` 下 `.vue/.js/.ts/.scss/.css/.less/.json/.wxss`；只计算数值形式的十六进制与 rgb/rgba 字面量，排除注释、图片二进制、base64 位图及 dist/node_modules。

- 原有颜色字面量：**299 处**。
- 原位置删除、替换或收归 Token：**286 处，涉及 85 种旧色值写法**。该数量含白色、阴影透明色等迁移，并非全部都是 Sage。
- 修改后全部字面量：**271 处**，含唯一源和自动生成文件的必要副本。
- 其中唯一源 `tokens.js`：39 处；生成的 `tokens.css`：73 处；生成的 `tokens.wxss`：73 处。
- Token 文件之外剩余 **86 处**，全部为原生页面/导航配置，页面样式和 Canvas 中没有分散的数值硬编码调色板。
- 指定旧色 `#557268 / #41594F / #7E9A8C / #3B49B8 / #4A5BD6 / #98A19D / #F6F7F5` 在上述源码中均为 **0 处**。

剩余原生硬编码用途：

| 色值 | 处数 | 用途 |
|---|---:|---|
| #F7F9F8 | 72 | pages.json、page-meta、navigation-bar 的窗口/页面/上下回弹背景 |
| #000000 | 11 | 微信原生 navigation-bar 的 front-color，平台仅支持黑/白 |
| #89938E | 1 | pages.json 底部导航未选中文字 |
| #31A47C | 1 | pages.json 底部导航选中文字 |
| #FFFFFF | 1 | pages.json 底部导航背景 |

Token 内字面量用于用户指定基础色、品牌色、7 类功能色及浅底、3 类营养素、4 类 BMI、趋势/运动次级色；透明变体用于已有遮罩、边框、阴影和图表填充，未改变阴影偏移、模糊、扩散或透明度参数（图表轨道/网格按指定新色例外替换）。

## 4. 各页面结果

| 页面/区域 | 结果 |
|---|---|
| 全局 | 页面 #F7F9F8、卡片白、次级面 #F3F5F4；正文 #18211E，辅助文字 #89938E |
| 首页 | 体重/能量/步数等普通数字墨色；体重趋势 Fresh Mint；能量正常圆环暖橙，超预算保留提醒色；步数蓝；饮水水位与进度青 |
| 首页营养素 | 蛋白质 #6C8FF0、碳水 #F2B84F、脂肪 #E77FA8；轨道 #E9EEEB；名称和数值保持中性 |
| 今日记录 | 饮食橙、运动蓝、饮水青、体重绿，只在原有小状态区域取色；完成判断不变 |
| 记录·体重 | 数字及历史体重墨色；保存按钮/趋势/下降 #31A47C；普通上升 #89938E；删除 #E56A63 |
| 记录顶部 Tab | 按当前体重/饮食/运动环境使用绿/橙/蓝，仅改变已有选中底、文字和阴影色 |
| 记录·饮食 | 饮食图标、圆弧、餐次选中和状态为橙；营养素圆环分三色；摄入/消耗和营养素数值墨色；主操作保留品牌绿 |
| 记录·运动 | 图标、类别选中、近 7 天主系列 #629DF2，次级 #A9C8F5；消耗数字墨色；主按钮 #31A47C |
| BMI | 记录页、健康档案、热量测算四段分别 #77A8D8 / #55B88A / #E7B85D / #E88378；当前值与已有指针按数值区间取色；没有修改 BMI 计算或状态判断 |
| 身体趋势 | 体重/BMI/体脂/腰围主系列 #31A47C、均线 #82C6AE；坐标标签 #89938E，网格 rgba(24,33,30,0.06) |
| 热量收支 | 摄入橙、消耗蓝，图例对应；原渐变柱改纯色，柱宽、间距、圆角等不变 |
| AI | 综合评分环、AI 标识/小状态紫色；背景保持中性，按钮保留品牌绿 |
| 我的 | 所有普通菜单图标 #66716C；清除数据图标危险红；菜单图标已有底盘中性；头像占位浅底 #EAF7F2、文字 #31A47C |
| 二级页面/周报 | 继承统一基础色、营养素/BMI 语义色；辅助文字加深；分享图标题白底墨字、普通体重上升中性 |

## 5. Canvas / uCharts / AppIcon

- 首页、记录页 Canvas、趋势页/全屏页 uCharts、分享卡均引用 `styles/tokens.js`，透明色通过共享 alpha 函数生成。
- 分享图直接加载的 PNG 也按 Token 重着色，与矢量兜底颜色同步。
- AppIcon 原有动态 `color` 支持保留；默认中性，显式功能环境色优先。兼容 variant 的运动和营养素映射已修正。
- 未新增图标背景；只替换已有背景、图标或状态的颜色。

## 6. 布局与 diff 自检

- 对比任务开始快照：Vue 模板节点、顺序、数量及非取色属性一致。
- Sass 编译后逐条比对非颜色声明：padding、margin、gap、width、height、font-size、font-weight、border-radius、display、flex/grid、定位、动画、阴影尺寸均未变化。
- Vue script 增量人工检查：仅颜色 import、颜色常量和图表颜色配置变化；新增的 BMI 函数仅用于显示取色，不修改业务分类。
- PNG 尺寸与 alpha 通道比对通过；底部导航 52,488 个 alpha 像素一致。
- `git diff --check` 通过。完整 git diff 含任务前已存在和工作区其他来源的修改；本次前端增量依据快照核对，未撤销其他修改。

## 7. 构建与待验证项

- `npm run build:mp-weixin`：通过，产物在 `miniapp/dist/build/mp-weixin`。
- 存在原依赖的 Sass legacy-js-api 弃用提示及 Node 模块类型提示，不影响构建；没有为消除提示改动项目依赖或业务配置。
- 尚未进行微信开发者工具/真机视觉验收。请验证：AppIcon mask 在基础库与 iOS/Android 的动态取色；三种记录 Tab 和主按钮按压态；BMI 四段边界与指针色；空数据/超预算/满进度；Canvas/uCharts 图例与分享图导出；底部导航图标刷新；字体辅助色在真机亮度下的可读性。
- 未运行后端测试：本次没有修改后端或业务逻辑。
