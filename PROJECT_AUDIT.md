# wx_fit 项目全面检查报告

> 检查时间：2026-09-15 ｜ 范围：`server/`（FastAPI 后端）+ `miniapp/`（uni-app 小程序）+ 部署与工程配置
> 方法：静态代码审查 + 运行时实证（前端测试实测、语法编译、构建产物体积、仓库状态核查）
> 结论：**代码质量高于同类个人项目**，尤其算术层严谨、注释密度高。但存在 **1 个可直接利用的严重安全漏洞** 和若干「危险默认值」问题，建议在上线前处理。

---

## 修复状态（2026-09-15 当日已处理）

| 编号 | 问题 | 状态 |
|---|---|---|
| P0-1 | `x-wx-openid` 任意账号接管 | ✅ 已修 + 实证验证 |
| P0-2 | `JWT_SECRET` 弱默认值 | ✅ 已修 + 启动自检 |
| P0-3 | `DEBUG` 默认 True | ✅ 已修 |
| P1-4 | 时区分裂 | ✅ 已收敛到 `core/time.py` |
| P1-5 | 前端 401 并发竞态 | ✅ 已修 |
| P1-6 | 头像上传内存 DoS | ✅ 已修改为流式读取 |
| P1-7 | CRON_TOKEN 时序比较 | ✅ 改用 `compare_digest` |
| P1-8 | 收藏份量每次启动被改写 | ✅ 改为一次性迁移 |
| P1-9 | CORS 通配 / `/docs` 暴露 | ✅ 已修 |
| P1-10 | openid 暴露 / avatar_url 可写 | ✅ 已收紧 |
| P2 | 配置分环境、JSON 兜底、gitignore、懒加载 | ✅ 已修 |
| P2 | CI、补测试（calc / 单位换算 / 安全配置） | ✅ 新增 59 个用例 |
| P2 | README / DEPLOY 文档债 | ✅ 已补全 |
| P2 | **巨型组件拆分** | ⏸ **未做** —— 理由见文末「关于组件拆分」 |

验证结果：后端 **95 个**单测全通过（原 46 + 新增 49），前端 **21 个**全通过（原 11 + 新增 10）。

---

## 一、先做这三件事（最紧急）

| # | 问题 | 位置 | 影响 |
|---|---|---|---|
| 1 | 无条件信任 `x-wx-openid` 请求头 | `server/app/api/v1/auth.py:110-112` | 公网部署下可**登录任意用户账号** |
| 2 | `JWT_SECRET` 弱默认值 | `server/app/core/config.py:26` | 未配 `.env` 时可自签 JWT |
| 3 | `DEBUG` 默认为 `True` | `server/app/core/config.py:13` | 连锁开放后门接口、SQL 全量落日志 |

---

## 二、严重问题（P0）

### 1. 任意账号接管：`x-wx-openid` 无条件信任 【安全·可利用】

```python
# server/app/api/v1/auth.py:107-117
async def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    wx_openid = request.headers.get("x-wx-openid")
    if wx_openid:
        openid = wx_openid          # ← 直接用请求头里的值登录
```

**为什么危险**：注释说「网关会注入」，这在**微信云托管 callContainer** 通道下成立（网关注入/覆盖真实 openid）。但 README 第 77 行推荐的上线方案是 **Docker Compose + Caddy**，而 Caddy 只是裸转发：

```caddyfile
# deploy/Caddyfile:3-5
your-domain.com {
    reverse_proxy server:8000      # ← 没有任何 header 清理
}
```

在这套部署下，攻击者一条命令即可接管任意账号：

```bash
curl -X POST https://your-domain.com/api/v1/auth/login \
  -H "x-wx-openid: 受害者的openid" -d '{"code":"x"}'
# → 返回该用户的 JWT
```

只要拿到任意用户的 openid（可通过 `/auth/me` 或其他途径），就能读写其全部体重/饮食/运动记录。

**修复**（任选，建议 A + B）：
- **A**：新增开关 `TRUST_OPENID_HEADER`（默认 `False`）。仅云托管部署时显式开启；公网部署必须关闭。
- **B**：Caddy/Nginx 层强制清理外部传入的该头：`header_up -x-wx-openid`。
- **C**：公网模式下禁止此分支，强制走 `code2session`。

---

### 2. JWT 密钥弱默认值 【安全】

```python
# server/app/core/config.py:26
JWT_SECRET: str = "please-change-this-to-a-random-string"
```

生产环境若遗漏 `.env`，密钥就是这句人人可见的常量（且仓库公开），攻击者可用任意 `user_id` 自签 token，绕过全部鉴权。

**修复**：
```python
JWT_SECRET: str = ""   # 必须显式配置

# 加启动自检
if not settings.JWT_SECRET and not settings.DEBUG:
    raise RuntimeError("生产环境必须配置 JWT_SECRET")
```
另外 `JWT_EXPIRE_DAYS = 30` 且无任何失效机制——token 签发后无法吊销，建议加 `jti` + 服务端黑名单，或缩短有效期配合刷新。

---

### 3. `DEBUG` 默认为 True，且是连锁开关 【安全】

`config.py:13` 的 `DEBUG: bool = True` 不是一个无害的默认值，它会同时打开：

| 后果 | 位置 |
|---|---|
| `/auth/test-login` 开放，任何人可获 JWT 冒充账号 | `auth.py:89-92` |
| `/subscribe/test-send` 开放，可刷订阅消息配额 | `subscribe.py:87-90` |
| SQLAlchemy `echo=True`，**全量 SQL 含用户数据落日志** | `database.py:15` |
| `uvicorn reload=True`，生产开自动重载 | `main.py:170` |

后门接口本身都写对了守卫（都判了 `if not settings.DEBUG`），问题是**默认值把门开着**。

**修复**：`DEBUG: bool = False`。本地开发在 `.env` 里显式打开。

---

## 三、中等问题（P1）

### 4. 时区处理是分裂的 —— 项目自己知道，但没统一 【正确性】

项目里有两派写法并存：

| 显式用北京时间（正确） | 依赖容器时区（脆弱） |
|---|---|
| `services/remind.py:25` `datetime.utcnow() + 8h`<br>`services/calendar_service.py:35` `_TZ_CN`<br>`services/werun.py:22` `_TZ_CN`<br>`services/scheduler.py:21` `timezone="Asia/Shanghai"` | `records.py` 115/210/298/374/430<br>`stats.py` 53/109/177/209/258<br>`export.py:27`<br>`foods.py:244`<br>`calc.py:20/172/175`<br>`weekly.py:53`<br>`ai_analysis.py:41` |

`remind.py:18` 的注释明确写着"不依赖容器时区（镜像未设 TZ 时 datetime.now() 是 UTC）"——说明作者遇到过这个问题，**但只在用到的 4 个地方修了**，核心业务（记体重/记饮食/趋势/每日汇总）仍是裸 `date.today()`。

目前没出事，靠的是 `server/Dockerfile:5` 的 `ENV TZ=Asia/Shanghai`。**这是一根隐形的支柱**：
- 云托管若走自己的构建而非该 Dockerfile → 失效
- 换基础镜像忘记保留 `ENV TZ` → 失效
- MySQL 会话时区与容器不一致 → `NOW()` 与 Python 侧漂移

一旦失效，中国用户 **00:00–08:00 之间记录会被归到前一天**，体重趋势、连续打卡天数、周报全部错位，且数据已入库难以修复。

**修复**：
```python
# 新建 server/app/core/time.py
_TZ_CN = timezone(timedelta(hours=8))
def today_cn() -> date: return datetime.now(_TZ_CN).date()
def now_cn()  -> datetime: return datetime.now(_TZ_CN)
```
全局替换 `date.today()` → `today_cn()`，让代码**不依赖部署环境的时区**。

---

### 5. 前端 token 过期时的并发竞态 【正确性】

```javascript
// miniapp/src/api/request.js:61-75
if (!refreshing) {
  refreshing = true;
  ...
} 
return reject(new Error("未登录"));   // ← 并发的其余请求直接失败
```

token 过期时首页通常并发发出 3–5 个请求。第一个触发重新登录，**其余全部立即 reject**，页面会出现数据空白或错误态。只有当用户下拉刷新才会恢复。

**修复**：把等待登录的请求排成队列，而不是丢弃：
```javascript
let loginPromise = null;
function ensureLogin() {
  if (!loginPromise) loginPromise = doLogin().finally(() => loginPromise = null);
  return loginPromise;
}
```

---

### 6. 头像上传先全量读入内存，再检查大小 【健壮性·DoS】

```python
# server/app/api/v1/auth.py:145-147
data = file.file.read()                      # ← 先无上限读
if len(data) > _MAX_AVATAR_BYTES:            # ← 后检查
    raise HTTPException(413, ...)
```
攻击者发送 1GB 请求体，服务端会先把它读进内存。文件类型嗅探（第 39-47 行）和 cid="clipboard" 都写得很好，唯独这里顺序反了。

**修复**：分块读取，累积超过阈值即 413。

---

### 7. CRON_TOKEN 用 `!=` 比较 【安全】

```python
# server/app/api/v1/subscribe.py:63
if request.headers.get("X-Cron-Token") != settings.CRON_TOKEN:
```
字符串 `!=` 是短路比较，存在时序侧信道。改用 `secrets.compare_digest(a, b)`。

---

### 8. `repair_favorite_portions` 每次容器启动都改写用户数据 【数据正确性】

```python
# server/scripts/init_db.py:137
favorites = db.query(FavoriteFood).filter(FavoriteFood.amount_g == 100).all()
```
而 `Dockerfile:17` 的 CMD 是 **每次容器启动都跑 `init_db.py`**。

这段迁移代码很克制（只动 `amount_g == 100` 的签名条目，注释也说明了动机），但 **100g 是用户的合法选择**——用户在新 UI 里明确选「克」并输入 100，也会被强行改成「一份」的量，而且每次重启都会被改回来。

**修复**：加一次性标记表（如 `schema_migrations`），跑过就不再跑。顺带建议把 `CMD` 里的种子导入改成可选开关。

---

### 9. CORS 与 API 文档 【安全】

```python
# server/app/main.py:127-131
allow_origins=settings.cors_origins,   # 默认 ["*"]
allow_credentials=True,
```
`*` 与 `allow_credentials=True` 是浏览器规范禁止的组合，实际会报错——既是无效配置，也说明生产没配白名单。应显式列出域名。

```python
# main.py:122
docs_url="/docs",   # 生产未关
```
生产建议 `docs_url=None if not DEBUG else "/docs"`。

---

### 10. 不必要的信息暴露 【安全·轻微】

- `auth.py:249` `/auth/me` 返回 `openid` —— 用户端不需要自己的 openid，去掉可减少攻击面（配合问题 1 尤其重要）。
- `auth.py:277-278` `/auth/profile` 允许客户端写入任意 `avatar_url`，可构造 SSRF 探测目标或污染展示。建议由服务端生成，不接受客户端传入。

---

## 四、轻微问题（P2）

| 问题 | 位置 | 说明 |
|---|---|---|
| **巨型单文件组件** | `record.vue` **1846 行**、`trend.vue` 1374、`profile.vue` 1207、`health.vue` 1057、`index.vue` 890 | 本项目最突出的可维护债。核心业务页尤其该拆（建议抽出 Composable + 子组件） |
| 生产地址硬编码 | `miniapp/src/config.js:23` | `BASE_URL` 写死云托管域名，切环境要改代码重新编译。建议按 `process.env.NODE_ENV` 分档 |
| 备案号疑似占位符 | `miniapp/src/config.js:36` | `蜀ICP备2026052569号-1X` 结尾的 `X` 请务必与工信部备案系统核对，填错会被拒审 |
| README 文档债 | `README.md` | 引用的 `docs/PLAN.md`、`docs/ui-design.html` **均不存在**；称 10 张表实际 **16 张**；项目名写 `fit-app` 实际 `wx_fit`；`docs/ui-design-v3.html` 已存在但未提及（仍称 v2 最新） |
| 无 CI | — | 无 `.github/`。而 `tests/test_food_portions.py:4` 注释写「在 CI/本地就跑失败」——**CI 并不存在**，测试长期可能没跑 |
| 核心算法零测试 | `services/calc.py` | docstring 写"方便单独测试"，但**没有任何 test_calc.py**。BMR/TDEE/BMI/MET 涉及健康数据准确性，`gender=0`、`height=0` 等分支未覆盖 |
| 单位换算无测试 | `utils/weight-unit.js` | 斤/公斤转换是体重数据的命脉，无测试保护 |
| `.gitignore` 不够通配 | `.gitignore:10` | 只忽略 `server/.env`，建议加 `.env*` + `!.env.example` |
| 主包体积 | `dist/build/mp-weixin` = **1.1MB** | 距微信 2MB 上限有空间，但已用掉一半且无分包。`manifest.json` 可加 `"lazyCodeLoading": "official"` |
| JSON 解析未兜底 | `services/wechat.py:44` | `resp.json()` 未捕获 `ValueError`，微信返回非 JSON 时会 500 |
| 公开仓库暴露生产地址 | `git remote` → public GitHub | 无密钥入库（已核查 ✓），但公网可直接打到你后端。`x-wx-openid` 漏洞因此更紧急 |

---

## 五、做得好的地方（值得保持）

检查不能只挑毛病，这几处做得比多数个人项目扎实：

1. **算术层严谨**：`calc.py` 的 Mifflin-St Jeor、`ACTIVITY_FACTORS`、MET 公式、BMI 中国标准（18.5/24/28）、腰围中心性肥胖标准（男 90 / 女 85）**逐项正确**，分级 tone（good/warn/bad）设计也便于前端统一着色。
2. **鉴权覆盖完整**：全量核对了 40+ 个路由，除公开/DEBUG 接口外**无遗漏** `Depends(get_current_user)`，且业务查询都带 `user_id` 过滤，无 IDOR。
3. **无 SQL 注入**：全项目仅 `main.py` 有 3 处固定 DDL 的 `text()`，其余全走 ORM。
4. **迁移代码有克制感**：`init_db.py` 按 name 同步不动 id（因为 `meal_records.food_id` 依赖）、只在 `changed` 时才 UPDATE、`repair_favorite_portions` 只动特定签名——作者对「不能碰历史数据」有清醒认识。
5. **仓库卫生干净**：290 个跟踪文件，`node_modules`/`dist` 均未入库，无 `.env` 或密钥泄漏（已用 `git ls-files` 核查）。
6. **注释质量高**：`food_portions.py`、`config.py`、`init_db.py` 的注释都在解释**为什么**，不是复述代码。
7. **前端测试实测通过**：`npm test` 11/11 全绿（份量换算 + 拍照识别），且有 `npm run test:portion-unit` 单独卡口。
8. **Dockerfile 时区意识**：显式 `ENV TZ=Asia/Shanghai` + 装 `tzdata`，说明踩过坑。

---

## 六、建议的处理顺序

**上线前必做**：问题 1（`x-wx-openid`）→ 2（JWT 密钥）→ 3（DEBUG 默认）→ 9（CORS/docs）

**上线前建议**：问题 4（时区统一）→ 5（401 竞态）→ 6（上传 DoS）→ 10（信息暴露）

**排期重构**：巨型组件拆分 → 补 `calc.py` 与 `weight-unit.js` 的测试 → 接 CI → 修 README 悬空引用

---

## 七、修复后复验结果（2026-09-15）

| 验证项 | 结果 |
|---|---|
| 后端语法编译（`compileall`） | ✅ 全部通过 |
| 后端单元测试 | ✅ **95 个**全通过（原 46 + 新增 49） |
| 前端单元测试 | ✅ **21 个**全通过（原 11 + 新增 10） |
| 应用真实启动（`TestClient` 走 lifespan） | ✅ 健康检查 200，建表与迁移链路正常 |
| `x-wx-openid` 伪造登录 | ✅ 实测被忽略，库内未生成受害者账号 |
| `openid` 是否仍出现在响应中 | ✅ 已移除（`/auth/me` 现返回 7 个字段） |
| 无 token / 假 token 访问受保护接口 | ✅ 均 401 |
| `DEBUG=false` + 现有 `.env` 弱密钥启动 | ✅ 精确列出 4 项问题并拒绝启动 |
| `DEBUG=true` 本地开发 | ✅ 放行，后门接口照常可用 |

> 补充：检查过程中发现 `server/.env` 实际存在（被 `.gitignore` 正确忽略，未入库 ✓），
> 其中 `JWT_SECRET` 仍是旧弱的默认串、`WX_MOCK_LOGIN=true`。本地开发无妨，
> **但若把这份文件拷到生产，会被新加的启动自检拦下** —— 这正是 fail-fast 想要的。

## 八、关于组件拆分（唯一未处理项）

报告列出了 `record.vue`(1846) / `trend.vue`(1374) / `profile.vue`(1207) / `health.vue`(1057)
几个巨型单文件组件。**本次没有拆分**，理由是实测后判断风险大于收益：

`record.vue` 拆开看是这么构成的 ——

| 区段 | 行数 | 说明 |
|---|---|---|
| `<style scoped>` | **861** | 近一半是样式 |
| `<template>` | 438 | 三个 tab 的表单与列表 |
| `<script setup>` | **543** | 真正的逻辑，且按体重/饮食/运动三段分区清晰 |

它「大」主要是因为样式和模板；逻辑层 543 行并不算失控，分区注释也清楚。

而拆分这两部分都得不偿失：
- **拆样式**：组件用了 `scoped lang="scss"`，抽到外部文件会丢掉 scoped 语义，引入类名冲突风险；
- **拆逻辑**：需要完整梳理三段之间的 ref 与副作用，而本项目当前**没有真机/模拟器验证手段**，
  改错就是「用户记不了体重」这种核心路径事故。

建议后续按「纯逻辑抽 Composable（如 `useRecordWeight`）+ 展示层抽子组件」增量拆，一轮只动一个 tab，
每轮用体验版验证。更合适的时机是 CI 稳定、并且有回归测试兜住核心路径之后。已记入 README 待办。

---

## 九、本次检查未覆盖的部分（如实说明）

- ~~**后端未做运行时验证**~~：修复阶段已安装依赖并完成实际运行，见第七章复验结果。
- **未全链路跑 `scripts/smoke_test.py`**：它需要一个常驻后端服务；已改为校验其依赖的
  `DEBUG` 后门在 `DEBUG=true` 下仍可用（实测 200），并补了失败时的排查提示。
- **UI 未做视觉走查**：本次是代码与工程检查，未打开真机/模拟器核对 `designs/` 与
  `docs/ui-design-v3.html` 的还原度。如需设计还原校验，可另做一轮。
- **组件拆分未执行**：理由见第八章，非遗漏。
- 以上各项均已如实标注，未假定其通过。
