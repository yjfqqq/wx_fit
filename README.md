# 减肥记录小程序（wx_fit）

> uni-app (Vue3) + FastAPI + MySQL ｜ 微信静默登录 ｜ Fresh Mint v3 UI（浅色单主题）
> CI：`.github/workflows/ci.yml`（push/PR 自动跑后端编译 + 单测、前端单测 + 构建）

## 项目结构

```
wx_fit/
├── server/          FastAPI 后端
│   ├── app/
│   │   ├── api/v1/        接口层（auth/records/foods/summary/stats/weekly/export/subscribe/food_*/ai_chat）
│   │   ├── core/          配置、数据库、JWT、鉴权依赖、time（统一业务时区）
│   │   ├── models/        SQLAlchemy 模型（16 张表）
│   │   ├── schemas/       Pydantic 请求/响应模型
│   │   ├── services/      calc（BMR/TDEE/MET 算法）、wechat、summary 重算、
│   │   │                  daily_score（每日评分）、budget（热量预算）、
│   │   │                  calendar_service（减肥日历聚合）、remind（打卡提醒）
│   │   └── db/seed_data.py  预置食物 697 条 / 运动若干
│   ├── scripts/
│   │   ├── init_db.py     建库建表 + 导入种子数据（幂等）
│   │   └── smoke_test.py  端到端冒烟测试
│   ├── tests/             unittest 单测（算法 / 安全配置 / 份量表 / 拍照 / 文本估算）
│   ├── requirements.txt
│   └── .env.example
└── miniapp/         uni-app 前端（Vue3 + Vite）
    └── src/
        ├── pages/           index / record / ai（AI 助手）/ trend / profile + goal、plan、info、health、remind（打卡提醒）、report、detail、food-custom
        ├── components/      AppIcon、FoodPhotoRecorder + calendar/（减肥日历 4 组件）
        ├── api/             request.js（自动带 token、401 自动重登）+ 接口封装
        ├── services/        reminder.js（系统每日提醒 + 微信订阅续订的统一封装，页面不直接调 wx 日历/订阅 API）
        ├── utils/           portion-unit / weight-unit / date / share-card / record-intent / water-log
        └── store/           Pinia 用户状态
```

## 后端启动

```bash
cd server

# 1. 建虚拟环境并安装依赖（只做一次）
python -m venv venv
venv\Scripts\pip install -r requirements.txt

# 2. 配置环境变量
copy .env.example .env
#   没装 MySQL：保持 .env 里 DB_ENGINE=sqlite，可立即体验
#   装了 MySQL：改成 DB_ENGINE=mysql 并填 DB_PASSWORD
#   本地开发 DEBUG=true 即可（默认值是 false——生产更安全，见下方「上线前必读」）

# 3. 初始化数据库（建表 + 导入食物库/运动库）
venv\Scripts\python scripts\init_db.py

# 4. 启动
venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

`DEBUG=true` 时打开 http://127.0.0.1:8000/docs 可看到全部接口的交互式文档；
生产默认关闭（`ENABLE_DOCS=true` 可单独开启），避免把接口清单暴露到公网。
跑 `scripts/smoke_test.py` 可端到端验证全流程（需先启动服务）。

测试：

```bash
cd server
python -m unittest discover -s tests -v     # 算法 / 安全配置 / 份量表 / 拍照识别
cd ../miniapp
npm test                                    # 份量换算 / 体重单位 / 拍照
```

## 前端启动

推荐用 **HBuilderX**：新建 uni-app Vue3 项目（或 `npx degit dcloudio/uni-preset-vue#vite`），
把 `miniapp/src/` 内容覆盖进去，运行到微信开发者工具。

命令行方式：

```bash
cd miniapp
npm install
npm run dev:mp-weixin
# 用微信开发者工具打开 dist/dev/mp-weixin
```

**后端地址**在 `miniapp/src/config.js` 里按编译环境自动切换：开发构建默认 `http://localhost:8000`（真机预览改成电脑的局域网 IP），生产构建固定 `https://api.kglog.cn`。改完重新编译。

**微信开发者工具**：详情 → 本地设置 → 勾选「不校验合法域名」（本地调试必须）。

## 上线前必读（安全）

**后端地址这类值可以写在源码里，但下面三处配错会直接导致账号被接管：**

| 配置 | 默认值 | 风险 |
|---|---|---|
| `TRUST_OPENID_HEADER` | `false` | 信任 `x-wx-openid` 请求头的开关。小程序端已改走 `https://api.kglog.cn` 直连 + `code2session` 登录，**生产必须保持 false**：一旦开启，任何人都能用 `curl -H "x-wx-openid: 他人openid"` 登录任意账号 |
| `JWT_SECRET` | 空 | 留空或用占位串 → 任何人可自签 token 绕过全部鉴权 |
| `DEBUG` | `false` | 连锁开关：开启后会暴露 `/auth/test-login` 后门、把含用户数据的 SQL 全量打进日志、并打开 uvicorn 自动重载 |

`DEBUG=false` 时应用会做**启动自检**：JWT 密钥是占位值、没配 AppID（等于全员共享账号）、CORS 通配、
公网部署却信任 openid 头 —— 任一命中就直接拒绝启动，而不是悄悄带病上线。

## 上线部署

生产后端对外域名为 `https://api.kglog.cn`，小程序端所有请求（`miniapp/src/config.js` 的
`production.baseUrl`）统一走该域名，不再使用微信云托管 `callContainer` 通道。

上线前必做：

1. 微信公众平台「开发 → 开发设置 → 服务器域名」：把 `https://api.kglog.cn` 加入
   **request 合法域名**；「我的」页导出 CSV 用到 `uni.downloadFile`，还需加入 **downloadFile 合法域名**。
   （头像与拍照识别均为 base64 JSON 提交，无需 uploadFile 域名。）
2. 服务端生产环境变量：`DEBUG=false`、`JWT_SECRET`（随机 48 位）、`WX_APPID` / `WX_SECRET`
   （真实小程序凭证，登录经 `wx.login` code → `code2session` 换 openid）、`WX_MOCK_LOGIN=false`、
   `TRUST_OPENID_HEADER=false`（公网域名部署**必须**关闭，否则伪造 `x-wx-openid`
   请求头即可登录任意账号）。
3. 域名的 HTTPS 证书与反向代理由部署侧负责；`DEBUG=false` 时后端会做启动自检，
   以上任一项配错会直接拒绝启动。

## 关键配置（server/.env）

相册保存还需要微信侧配置：在微信公众平台的「用户隐私保护指引」中，声明保存图片到用户相册及用途（例如：用户主动保存周报图片），提交并生效。客户端在用户点击保存时通过 `wx.requirePrivacyAuthorize` 同步隐私同意，再调用 `wx.saveImageToPhotosAlbum`。隐私声明未覆盖相册保存时，仅修改代码或在手机中打开相册权限不能解决 `privacy api banned` / `api scope is not declared in the privacy agreement`。保存失败的具体原因可在开发者工具 Console 中查看 `[周报海报] 保存失败` 的 `stage` 和 `errMsg`。

| 配置 | 说明 |
|---|---|
| `DB_ENGINE` | `mysql`（正式）或 `sqlite`（本机无 MySQL 时体验用） |
| `WX_MOCK_LOGIN` | `true`：跳过真实微信登录，返回固定 openid。**没配 AppID 时后端本就会自动走 mock**，所以本地一般不用显式开；生产必须为 `false` |
| `WX_APPID` / `WX_SECRET` | 小程序后台拿到后填入 |
| `TRUST_OPENID_HEADER` | 生产一律 `false`（小程序端已改走公网域名直连，不再经过 callContainer 网关） |
| `DEBUG` | 本地 `true`；生产 `false`（默认），详见上方表格 |
| `ENABLE_DOCS` | 生产想开交互式文档时设为 `true` |

## 业务时区

**业务日期一律按北京时间（UTC+8）计算，代码里不要再用 `date.today()`。**
统一入口是 `server/app/core/time.py` 的 `today_cn()` / `now_cn()` / `now_cn_naive()`。

原因：过去 `remind.py` / `calendar_service.py` / `werun.py` 各自写了 UTC+8，
而 records / stats / export / calc 等十余处直接用 `date.today()` 依赖容器时区，
只靠 Dockerfile 的 `ENV TZ=Asia/Shanghai` 兜着。一旦换镜像或走云托管自建链路丢掉这个 ENV，
凌晨 0–8 点的记录就会串到前一天且难以修复。现在这些模块已全部收敛。

## 已实现

### 账号与数据

- [x] 微信静默登录 + JWT 鉴权（正式 AppID 与 mock 模式可切换）
- [x] 头像上传走统一 API（base64 JSON 提交，前端压至 300px，服务端限 96KiB）
- [x] 体重 / 饮食 / 运动 / 步数记录增删查，写入自动重算每日汇总
- [x] 数据导出 CSV（带 BOM 防 Excel 乱码，含体脂率/腰围列）

### 首页

- [x] 自定义毛玻璃 tabBar：贴底胶囊圆角、磨砂半透明底，选中图标 spring 弹出 +
      图标/文字变青绿；4 个 tab 页选中态自动同步，弹层打开时 tabBar 自动隐藏
- [x] 体重卡：canvas 体重趋势曲线 + 目标进度条，大数字统一一位小数（142.0 斤 / 71.0 公斤）
- [x] 今日能量卡：热量进度环 + 营养构成（蛋白质/碳水/脂肪 实际 vs 目标）
- [x] 步数卡：半圆进度环 + 跑步图标；微信运动同步（进页静默、首点卡片授权）、
      公里/千卡估算、步数目标可自定义（本地存储，预设 5 档 + 自定义输入）、「点击同步」提示
- [x] 饮水卡：目标可设（ml）、单杯记录、按天记录明细可删单条、月历切换查看当月每日饮水量
- [x] 今日记录卡：三餐/饮水/体重/运动完成度一览（2/4），未录项点击直达补记

### 图表与报告

- [x] 每日总览 / 月历打卡 / 体重趋势（uCharts 平滑曲线 + 点击查看数值）/ 热量收支 / 总体概览
- [x] 减肥日历：整月评分/等级/体重/三状态点/运动标记 + 月度统计，点某天看详情并可补记历史
      （评分只按当天行为完成度：体重 20 + 饮食 30 + 热量达标 30 + 步数 20，
      未授权微信步数时重分配为 25/35/40，仍可拿满分）
- [x] 体型四维趋势（体重/BMI/体脂率/腰围）四指标切换曲线 + 分级标准
      （BMI 中国标准、体脂按性别、腰围按中心性肥胖标准）
- [x] 减肥周报 + 一键分享图：体重变化、连续记录、平均摄入/步数、体脂/腰围分级徽章、
      规则点评；分享图可在本地渲染 PNG 预览（`miniapp/scripts/render_card_preview.mjs`）

### 算法与 AI

- [x] BMR（Mifflin-St Jeor）/ TDEE / 热量预算（安全下限保护）/ BMI 中国标准
- [x] 本地规则分析：评分、阶段判断、风险提醒、建议（体脂/腰围参与风险判断），无 AI 成本
- [x] 拍照识别食物（DeepSeek 视觉模型，结果可改可删，详见下方章节）

### 饮食与图标体系

- [x] 饮食双通道：快速记录（只写一句话）与查库记录（自动带热量）；支持自定义食物
- [x] 食物库 150+ 条（支持拼音首字母搜索）、运动库 53 条（MET 估算消耗）
- [x] 全项目图标统一 Tabler Icons，走 `miniapp/scripts/gen_icons.py` 按需生成，
      并支持场景色变体（energy/sport/water/meal/protein/carb/fat 等）
- [x] 打卡提醒双通道：手机系统每日提醒（`wx.addPhoneRepeatCalendar`，主，不依赖订阅次数）
      + 微信智能遗漏提醒（一次性订阅，辅；APScheduler 每天检查、当天未记录且有未消费授权才发，
      `remind_logs` 按用户按天去重）

## 拍照识别食物


饮食页选择餐次后，点击「拍照识别」或「从相册选」。照片自动压缩并通过统一 API
通道识别；结果支持修改食物名称、克数、每100克热量及移除误识别项，确认后整批记录，
自动更新当日摄入和趋势汇总。照片不写入本项目的数据库或磁盘，记录标记为「拍照估算」。
识别不能精确测量份量和用油，界面展示的热量均为估算值；未识别到食物时不会创建记录。

拍照识别复用现有 DeepSeek 的 `AI_API_KEY` 与 `AI_API_BASE`，不需要额外密钥。
默认视觉模型为 `deepseek-v4-flash-vision-exp`，也可通过 `FOOD_VISION_MODEL` 配置。
`AI_API_BASE` 默认 `https://api.deepseek.com/v1`，不要包含 `/chat/completions`。
按 [DeepSeek 官方图像理解文档](https://api-docs.deepseek.com/zh-cn/guides/vision/)
以 `image_url` 传入 base64 图片；关闭思考模式并开启 JSON 输出以减少等待及格式错误。
修改配置后重启后端即可生效。密钥仅放后端，不能写入小程序源码。
微信云托管需要可访问 DeepSeek 的公网出口。未配置密钥时入口提示未开通，保留手动记录。
生产 Compose 已接入同名变量；微信云托管请在服务环境变量中配置。

接口：`GET /api/v1/foods/photo/config`、`POST /api/v1/foods/photo/recognize`
（`image_base64`，纯 base64，最长90KiB）、`POST /api/v1/records/meal/photo`
（`request_id` UUID、`record_date`、`meal_type`、`items`）。所有接口要求登录。
每项包含 `name`、`amount_g`、`calories_per_100g`；后端重新计算每份热量。
保存和每日汇总使用同一个事务；同一用户、同一个 `request_id` 重试返回原结果，
改变内容后复用该 ID 返回409。新建的 `photo_meal_submissions` 表由启动时自动补齐。
网络异常时页面保留提交内容，可重试保存；保存前可以调整，首次提交后锁定以保证去重。

本地验证（无需真实密钥、不读写业务库）：

```bash
cd server
python -m unittest discover -s tests -v
cd ../miniapp
npm run test:food-photo
npm run build:mp-weixin
```

真机验收：先选历史日期和餐次→拍照/选相册→修改克数→确认记录→核对该日汇总；
再验证取消选图、拒绝相机权限、非食物照片、断网后重试保存。

## 打卡提醒（双通道）

入口：「我的 → 打卡提醒」（`miniapp/src/pages/profile/remind.vue`），两条相互独立的通道：

| 通道 | 实现 | 平台限制 |
|---|---|---|
| 每日固定提醒（推荐） | 前端 `wx.addPhoneRepeatCalendar` 写入手机系统日历（每天重复，标题「记录今日体重」） | 与订阅消息一样**只能在用户点击手势里调用**（先 await 或放弹窗回调里会报 TAP gesture 错误）；微信**没有删除/修改日历事件的 API**，关闭或改时间后需用户到手机系统日历手动删除旧日程（页面已做明确提示） |
| 微信智能提醒 | 一次性订阅：点「续订下一次提醒」授权 → `subscribe_grants` 记一条；APScheduler 每天检查，当天没记录体重的用户消耗一条授权发送 | 一次授权对应一次发送额度；`reject/ban` 不登记；0 额度时开关保持开启、只引导续订，不自动关闭 |

后端接口：`/subscribe/status`（含 `system_reminder_enabled/time`、`wechat_reminder_enabled`、
`available_subscribe_count`）、`/subscribe/system-reminder`（同步系统提醒设置状态）、
`/subscribe/toggle`（微信通道开关）、`/subscribe/grant`（登记授权）。
`remind_settings` 的 `system_reminder_enabled` / `system_reminder_time` 两列由幂等迁移补齐：
`scripts/init_db.py` 的一次性迁移 `remind_settings_system_columns`（容器启动时自动执行、
`schema_migrations` 打标记不重复 ALTER）+ `app/main.py` 启动兜底 `_ensure_remind_columns`，
两条路径互相兜底、都可重复执行，**老库无需手工 SQL**。

上线前置与验证：

- 小程序后台「用户隐私保护指引」需声明**「日历（仅写入）」**权限，否则正式环境调用日历 API 会失败（体验版可能正常）。
- 开发者工具不支持日历 API（会走 fail 分支给出提示），**系统提醒必须真机验证**；真机能力检测用
  `wx.addPhoneRepeatCalendar` 函数存在性 + `canIUse`，不按环境预判。
- 日历调用显式传入开始时间、5 分钟后的结束时间、`repeatInterval=day`、`alarm=true`，
  不设置 `repeatEndTime`（按微信定义持续重复）。API 成功只代表写入请求成功，不能读取日程验证。
  真机需检查明天、后天是否都有日程、重复规则是否为每天、通知是否开启。若详情是每天但未来没有日程，
  请在系统日历重新保存重复规则或新建每日重复日程；非零时长的兼容调整仍需按机型验证。
- 页面按账号保存本机添加时间，修改时间后退出重进仍会提示待同步，并始终提供重新添加入口。
  清理缓存、换设备或旧版没有本机凭据时显示「待确认日历」，不据此断言已有日程不存在。
- 旧提醒云函数及构建时复制云函数的逻辑已移除。微信提醒由服务器内置 APScheduler 每天北京时间
  `WX_REMIND_HOUR:05` 触发（默认 22:05）；`CRON_TOKEN` 仅保护手动排查入口，不会关闭内置任务。
  每轮扫描输出执行摘要，逐用户发送失败记录微信错误码。已部署到云开发平台的旧 `remind-caller`
  及其定时触发器需在控制台停用/删除，删除本地文件不会自动删除平台上的函数。
