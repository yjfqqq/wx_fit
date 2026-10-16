# wx_fit 生产 API 切换报告

> 日期：2026-10-16 ｜ 范围：微信小程序端全部自建后端请求统一切换到 `https://api.kglog.cn`

## 一、结论

小程序端所有自建后端请求（业务 / 登录 / 用户信息 / AI / 上传 / 下载）已统一走生产域名
`https://api.kglog.cn`；旧云托管地址（`*.sh.run.tcloudbase.com`）、`wx.cloud.callContainer`
通道、内网 IP、mock 通道均已清除。生产构建已通过，产物中不存在任何不应保留的旧地址。

## 二、统一 API 配置文件

**`miniapp/src/config.js`** —— 全项目唯一后端地址来源，按编译环境自动切换：

| 环境 | 触发命令 | 地址 |
|---|---|---|
| development | `npm run dev:mp-weixin` | `http://localhost:8000/api/v1`（真机调试可改本机局域网 IP） |
| production | `npm run build:mp-weixin` | `https://api.kglog.cn/api/v1` |

所有请求经统一封装 `miniapp/src/api/request.js`（`BASE_URL + path`），页面/组件零硬编码域名。

## 三、修改文件清单（16 个）

**小程序端（核心）**

| 文件 | 改动 |
|---|---|
| `miniapp/src/config.js` | production 地址 → `https://api.kglog.cn/api/v1`；删除 `CLOUD_ENV_ID`/`CLOUD_SERVICE`；补域名白名单说明 |
| `miniapp/src/api/request.js` | **请求层重构**：`wx.cloud.callContainer` → `uni.request` 直连 BASE_URL；登录改 `wx.login` code → `POST /auth/login`（code2session）；GET 参数剔除空值；超时 20s；401 并发重登逻辑保留 |
| `miniapp/src/App.vue` | 删除 `wx.cloud.init` 与云托管初始化 |
| `miniapp/src/api/index.js` | 头像 base64 注释同步（去掉 callContainer 表述） |
| `miniapp/src/store/user.js` | 头像缓存/注释同步；`staticRoot` 随 BASE_URL 自动生效 |
| `miniapp/src/pages/profile/profile.vue` | 导出 CSV 改为 `${BASE_URL}/export/records.csv`（避免路径重复拼接）；注释同步 |
| `miniapp/src/utils/food-photo.js` | 拍照识别注释同步 |
| `miniapp/cloudfunctions/remind-caller/index.js` | 定时提醒云函数 hostname → `api.kglog.cn` |
| `miniapp/cloudfunctions/remind-caller/package.json` | 描述文案同步 |

**仓库与后端（配套）**

| 文件 | 改动 |
|---|---|
| `cloudbaserc.json` | `TRUST_OPENID_HEADER`：`true` → **`false`**（公网域名部署必须关，防伪造头登录） |
| `server/.env.example` | TRUST 说明改写；超时口径 15s → 20s；拍照识别说明同步 |
| `server/app/core/config.py` | `AI_TIMEOUT` 注释同步（20s 客户端超时） |
| `server/app/api/v1/auth.py` | 头像 96KiB 上限注释、上传/取头像 summary 同步 |
| `server/app/schemas/auth.py`、`food_photo.py` | docstring/注释同步（头像与照片的 base64 限制口径） |
| `README.md` | 「上线部署」重写：新域名、域名白名单、生产环境变量清单；TRUST 相关表述更新 |

## 四、请求链路核查（需求 4）

| 调用点 | 现状 |
|---|---|
| 封装请求 `http.get/post/put/del` | ✅ `uni.request` → `BASE_URL` |
| 登录 `doLogin` | ✅ `wx.login`（`provider: "weixin"`）→ `POST /auth/login` |
| `uni.uploadFile`（头像 multipart 备用通道 `uploadFile()`） | ✅ `BASE_URL` |
| `uni.downloadFile`（导出 CSV） | ✅ `BASE_URL`（`/export/records.csv`） |
| AI 接口（`/ai/chat`、拍照识别、文本估算、趋势分析） | ✅ 经 `api/index.js` → `request.js` |
| 用户信息 / 体重 / 饮食 / 运动 / 饮水 / 步数 / 订阅提醒 | ✅ 同上，全部统一封装 |
| 云函数 remind-caller（定时提醒） | ✅ `https://api.kglog.cn` |
| `wx.request` 直调 / axios / fetch | ✅ 不存在 |

**路径拼接核查（需求 9）**：`BASE_URL` 自带 `/api/v1`，各调用只拼业务路径，无
`https://api.kglog.cnhttps://...`、无 `/api/api/` 类重复；头像静态回退地址
`staticRoot + "/uploads/avatars/..."` 归一到 `https://api.kglog.cn`。

## 五、微信登录与生产安全（需求 8）

- 登录链路：`wx.login` code → 正式后端 `code2session` 换 openid → JWT；前端**不保存任何
  密钥**（全仓库检索前端无 AppSecret / WX_SECRET）。
- `WX_MOCK_LOGIN`：生产必须 `false`。后端在 `DEBUG=false` 时的启动自检会强制拦截
  （未配 AppID / 开启 mock / 弱 JWT / CORS 通配 / 信任 openid 头 → 直接拒绝启动）。
- `TRUST_OPENID_HEADER`：`cloudbaserc.json` 已改为 `false`。**注意：该改动需重新部署/重启
  线上实例才会生效**；只要服务可经公网域名访问，开启它就是「凭一个请求头登录任意账号」。
- openid 连续性：同一小程序 AppID 下，网关注入与 `code2session` 得到的 openid 一致，
  切换后老用户数据不会分裂。

## 六、保留的旧地址（及保留原因）

| 位置 | 内容 | 保留原因 |
|---|---|---|
| `miniapp/src/config.js` | `http://localhost:8000/api/v1` | **开发环境地址**，仅 dev 构建生效（需求 7 要求保留开发能力）；生产构建不包含 |
| `server/scripts/smoke_test.py` | `http://127.0.0.1:8000` | 本地冒烟测试工具，非小程序请求 |
| `server` 注释（`.env.example`、`wechat.py` 等） | `http://api.weixin.qq.com` | 第三方微信接口的「内网直连」备选写法（默认值是 https），非自建后端 |
| `server` 配置默认值 | `DB_HOST=127.0.0.1` | 数据库地址，非对外 API |
| 服务端历史注释 | 提及 `callContainer` | 描述 `TRUST_OPENID_HEADER` 安全逻辑与测试理由，非请求地址 |
| `README.md` | `127.0.0.1:8000/docs`、localhost 提示 | 本地开发文档 |

另有第三方/官方域名按需求 5 保留：`https://api.deepseek.com/v1`（AI）、`https://api.weixin.qq.com`
（微信开放接口）、`https://beian.miit.gov.cn`（ICP 备案查询）、`apis.map.qq.com`（项目中未使用，未动）。

## 七、验证结果（需求 13）

- 前端单测 `npm test`：**21/21 通过**
- 后端 `compileall` 通过；`unittest discover`：**108/108 通过**
- 微信小程序生产构建 `npm run build:mp-weixin`：**成功**（DONE Build complete. + 云函数拷贝）
- 产物复核 `dist/build/mp-weixin`：唯一后端域名为 `https://api.kglog.cn`；
  无 `tcloudbase` / `callContainer` / `localhost` / `http://` / 内网 IP

## 八、上线前必做 / 可能影响上线的问题

1. **微信公众平台域名白名单（硬性前置）**：「开发 → 开发设置 → 服务器域名」把
   `https://api.kglog.cn` 加入 **request 合法域名**；导出 CSV 用到 `uni.downloadFile`，
   还需加入 **downloadFile 合法域名**。不配则真机/线上请求全断。
   （头像与拍照识别均为 base64 JSON 提交，无需 uploadFile 域名。）
2. **生产环境变量**：`DEBUG=false`、`JWT_SECRET`（随机 48 位）、`WX_APPID`/`WX_SECRET`
   （与小程序 `wxc3ccac8c75be2ede` 一致）、`WX_MOCK_LOGIN=false`、
   `TRUST_OPENID_HEADER=false`、`CORS_ORIGINS` 留空或列具体域名（勿用 `*`）。
   任一项配错，后端启动自检会直接拒绝启动（这是有意设计）。
3. **重新部署**：`cloudbaserc.json` 的 TRUST 改动需重新部署实例才生效；`remind-caller`
   云函数改动需在开发者工具重新上传部署（否则定时提醒仍打旧域名）。
4. 旧云托管服务建议**下线**，避免双后端并存；旧实例若仍开着 `TRUST_OPENID_HEADER=true`
   且有公网入口，存在伪造 `x-wx-openid` 登录风险。
5. `remind-caller` 的 `X-Cron-Token` 明文硬编码在仓库中，且需与服务端 `CRON_TOKEN` 一致；
   建议上线后轮换一次。
6. 域名侧需为 `api.kglog.cn` 配置有效 HTTPS 证书（小程序强制 HTTPS），域名需完成 ICP 备案。

> 本报告为一次性切换记录，不属于运行时代码；如需存档可保留，否则可直接删除。
