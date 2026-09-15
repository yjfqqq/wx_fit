# 减肥记录小程序（wx_fit）

> uni-app (Vue3) + FastAPI + MySQL ｜ 微信静默登录 ｜ 活力青绿「治愈自然」UI
> 设计规范最新稿:`docs/ui-design-v4.html`（「晨蓝」配色）｜ 历史稿:v3 `docs/ui-design-v3.html`、v2 `docs/ui-design-v2.html`
> 富态组件稿:`docs/ui-richness.html` ｜ 可交互预览:`docs/weekly-report-preview.html`、`docs/share-card-icon-preview.html`
> CI：`.github/workflows/ci.yml`（push/PR 自动跑后端编译 + 单测、前端单测 + 构建）

## 项目结构

```
wx_fit/
├── server/          FastAPI 后端
│   ├── app/
│   │   ├── api/v1/        接口层（auth/records/foods/summary/stats/weekly/export/subscribe/food_*）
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
        ├── pages/           index / record / trend / profile + goal、plan、info、health、report、detail、food-custom
        ├── components/      AppIcon、FoodPhotoRecorder + calendar/（减肥日历 4 组件）
        ├── api/             request.js（自动带 token、401 自动重登）+ 接口封装
        ├── utils/           portion-unit / weight-unit / date / share-card / record-intent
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

**后端地址**在 `miniapp/src/config.js` 里切换（三档：开发者工具模拟器 / 真机预览局域网 IP / 正式域名），改完重新编译。

**微信开发者工具**：详情 → 本地设置 → 勾选「不校验合法域名」（本地调试必须）。

## 上线前必读（安全）

**后端地址、云环境 ID 这类值可以写在源码里，但下面三处配错会直接导致账号被接管：**

| 配置 | 默认值 | 风险 |
|---|---|---|
| `TRUST_OPENID_HEADER` | `false` | 设为 true 却**不是**跑在微信云托管网关后面时，任何人都能用 `curl -H "x-wx-openid: 他人openid"` 登录任意账号。只有请求必经 callContainer 网关时才开 |
| `JWT_SECRET` | 空 | 留空或用占位串 → 任何人可自签 token 绕过全部鉴权 |
| `DEBUG` | `false` | 连锁开关：开启后会暴露 `/auth/test-login` 后门、把含用户数据的 SQL 全量打进日志、并打开 uvicorn 自动重载 |

`DEBUG=false` 时应用会做**启动自检**：JWT 密钥是占位值、没配 AppID（等于全员共享账号）、CORS 通配、
公网部署却信任 openid 头 —— 任一命中就直接拒绝启动，而不是悄悄带病上线。

部署到 **Docker Compose + Caddy** 时，除了保持 `TRUST_OPENID_HEADER=false`，
`deploy/Caddyfile` 里还要在网关层剥掉客户端伪造的身份头：`header_up -x-wx-openid`。

## 上线部署

见 [`deploy/DEPLOY.md`](deploy/DEPLOY.md)：Docker Compose 一键起 MySQL + 后端 + Caddy 自动 HTTPS，
含备案、DNS、备份、提审注意事项的完整 runbook。环境变量模板见 `deploy/.env.production.example`。

## 关键配置（server/.env）

| 配置 | 说明 |
|---|---|
| `DB_ENGINE` | `mysql`（正式）或 `sqlite`（本机无 MySQL 时体验用） |
| `WX_MOCK_LOGIN` | `true`：跳过真实微信登录，返回固定 openid。**没配 AppID 时后端本就会自动走 mock**，所以本地一般不用显式开；生产必须为 `false` |
| `WX_APPID` / `WX_SECRET` | 小程序后台拿到后填入 |
| `TRUST_OPENID_HEADER` | 仅「部署在微信云托管、请求必经网关」时设为 `true`，其余情况一律 `false`（详见上方「上线前必读」） |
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

- 微信静默登录 + JWT 鉴权（正式 AppID 与 mock 模式可切换，切换方法见下表）
- 头像上传/读取走 `wx.cloud.callContainer`（base64），不受小程序域名白名单限制：
  `POST /auth/avatar-base64` 上传、`GET /auth/avatar-data` 取 data URI。
  云托管限制：文本请求体 ≤ 100KiB（前端先压到 300px/200px）、容器不保证持久化，
  原 `POST /auth/avatar`（multipart）保留给本地 http 调试使用
- 体重 / 饮食 / 运动三类记录的增删查，写入自动重算每日汇总
- 饮食双通道：快速记录（只写一句话）与查库记录（自动带热量）
- 食物库 150+ 条（支持拼音首字母搜索 jxr→鸡胸肉）、运动库 53 条（MET 估算消耗）
- 自定义食物
- 每日总览 / 月历打卡 / 体重趋势（7 日均线，uCharts 平滑曲线 + 点击查看数值）/ 热量收支 / 总体概览
- 减肥日历（趋势页顶部「趋势 / 日历」二级切换，不占底部 Tab）：`GET /summary/calendar?year=&month=`
  实时返回整月每天的得分 / 等级 / 体重 / 三个状态点（体重·饮食·步数）/ 运动标记，外加月度统计
  （记录天数、优秀天数、热量达标、运动天数、平均步数、体重变化、腰围变化、连续记录、本月最长连续）；
  点某天开底部弹层看 `GET /summary/day?date=` 的详情并可补记历史数据（带日期跳到记录页）。
  **评分只按当天行为完成度**，与体重涨跌无关：体重 20 + 饮食 30 + 热量达标 30 + 步数 20，
  未授权微信步数时重分配为 25 / 35 / 40（仍可拿满分）；热量达标 = 目标 ×0.8 ~ ×1.1（只吃 500 不给分），
  饮食完成 = 早/午/晚三个主餐里记够 2 个；运动不计分只做展示。分数查询时现算不落库，
  补记后立刻生效；未来日期不评分不判失败；CSS Grid 7 列周一为首，纯 Vue + CSS 实现，无日历库
- 体型四维趋势（体重 / BMI / 体脂率 / 腰围）：`GET /stats/body` 一次返回四条序列（含 7 日均线、
  区间变化、分级），趋势页四指标 Tab 切换曲线；BMI 按中国标准分级，体脂按性别分级
  （男 10~20% / 女 18~28% 为正常），腰围按中心性肥胖标准（男 ≥90cm / 女 ≥85cm 超标）；
  BMI 依赖身高档案，体脂/腰围没填的日子断线不插值。`GET /stats/plan` 也顺带返回 90 天内
  最近一次体脂/腰围与分级，首页体重卡直接以胶囊展示
- 减肥周报（周报页 + 一键分享图）：`GET /weekly/report` 实时聚合最近一个完整自然周——
  体重起止与变化、连续记录、平均摄入/步数、运动次数、热量预算达成，以及体脂率/腰围的
  最近值 + 本周变化 + 性别分级徽章（周内没量时回看 28 天取最近一次，但不虚构变化）；
  「本周做得最好 / 可以改进 / 下周目标」规则点评会用到体脂/腰围（如体脂下降亮点、
  腰围超标建议加有氧）。分享图可用 `miniapp/scripts/render_card_preview.mjs` 在本地渲染
  成 PNG 预览（@napi-rs/canvas 跑真实 share-card.js，无需微信开发者工具，
  效果见 `docs/share-card-preview-*.png`）
- BMR（Mifflin-St Jeor）/ TDEE / 热量预算（安全下限保护）/ BMI 中国标准
- 本地规则分析：评分、阶段判断、风险提醒、建议（无 AI 成本）；体脂/腰围有记录时
  会参与风险判断（腰围超标、体脂肥胖提醒，体重降但体脂不降时提醒保肌肉）
- 数据导出 CSV（「我的」页入口，带 BOM 防 Excel 乱码；含体脂率/腰围列）
- 趋势页 uCharts 图表（@qiun/ucharts，canvas 2d 高分屏适配，点击查看数值）
- TabBar 图标素材（4 枚 **Tabler Icons** 线性图标，81×81 PNG 灰/绿两态，路径 `miniapp/src/static/tabbar/`；
  生成脚本 `miniapp/scripts/gen_icons.py`，从 Iconify 的 `tabler` 集合取 SVG 后由 sharp 栅格化成 PNG，
  改色或换图标直接重跑脚本。全项目图标统一用 Tabler，新增图标请走同一脚本，别混别的图标库）
- 每日体重打卡提醒（微信订阅消息）：「我的」页开启 → 每天定时推送给当天还没记体重的用户。
  需在小程序后台申领模板，把模板 ID 填到 `server/.env` 的 `WX_TEMPLATE_ID` 后重启后端生效；
  定时任务在 `WX_REMIND_HOUR`（默认 22 点）由容器内 APScheduler 触发，模板字段映射见 `app/services/wx_message.py`。
  注意：微信云托管没有平台级定时任务，容器需保持最小实例 ≥1；多实例重复发送由
  `remind_logs` 表（user_id+send_date 唯一）去重，每用户每天最多一条。
  另有 `POST /subscribe/remind-cron`（配 `CRON_TOKEN` 后启用）留作外部触发入口（如云函数定时触发器）
- 微信运动步数同步：首页「今日步数」卡片，进页静默同步（首次点卡片授权 scope.werun）。
  前端 wx.login + wx.getWeRunData → 后端 jscode2session 换 session_key 解密（AES-128-CBC，
  依赖 cryptography）→ 按天入库 `step_records`；接口 `POST /records/steps/sync`、`GET /records/steps`。
  需真实 AppID/AppSecret（WX_MOCK_LOGIN=false），mock 模式无 session_key 不可用

## 拍照识别食物

饮食页选择餐次后，点击「拍照识别」或「从相册选」。照片自动压缩并通过现有云托管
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

## 待办

- [ ] 上线部署（需备案域名 + HTTPS，见 `deploy/DEPLOY.md`）
- [ ] 上线前核对 `miniapp/src/config.js` 里的 `ICP_NUMBER` 与工信部备案号逐字一致
- [ ] `Dockerfile` 的 CMD 每次容器启动都会跑 `init_db.py`；量大之后建议把种子导入改成可选开关
- [ ] 巨型组件拆分：`record.vue`（1846 行）、`trend.vue`（1374 行）、`profile.vue`（1207 行），
      建议按「纯逻辑抽 Composable + 展示抽子组件」的方式增量拆，不要一次重写
- [ ] `miniapp/` 下同时存在 `package-lock.json` 与 `pnpm-lock.yaml`，选一个包管理器并删掉另一份锁文件

## 已知取舍

- 登录有两个通道：云托管走 `wx.cloud.callContainer`（网关注入 openid），本地走 `code2session`。
  前者依赖网关存在，所以信任该头需要显式开关，默认关闭。
- 头像主存数据库而非磁盘（云托管容器不持久化文件系统），落盘那份只是本地调试的兼容路径。
- 体重单位换算在前端做，接口一律收 kg，避免单位在库里混存。
