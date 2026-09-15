/**
 * 后端地址按编译环境自动切换，不要把生产域名写死在源码里。
 *
 *   npm run dev:mp-weixin   → development（默认 localhost:8000）
 *   npm run build:mp-weixin → production（云托管域名）
 *
 * 真机预览要连本机后端时：把 development.baseUrl 改成电脑的局域网 IPv4
 * （cmd 跑 ipconfig 看），手机与电脑连同一个 WiFi，
 * 并在微信开发者工具「详情 → 本地设置」勾选「不校验合法域名」。
 *
 * 注意：业务请求实际不走这里 —— 它们经 wx.cloud.callContainer 通道
 * （见 api/request.js），BASE_URL 只服务于本地调试用的 multipart 上传。
 */
const API_CONFIG = {
  development: {
    baseUrl: "http://localhost:8000/api/v1",
  },
  production: {
    baseUrl: "https://fit-api-308124-5-1307205988.sh.run.tcloudbase.com/api/v1",
  },
};

const _env = process.env.NODE_ENV === "production" ? "production" : "development";

export const BASE_URL = API_CONFIG[_env].baseUrl;

// 微信云托管：登录通过 callContainer 获取网关注入的 x-wx-openid。
// 注意该 head 只有在请求必经网关时才可信，见 server 端 TRUST_OPENID_HEADER 说明。
export const CLOUD_ENV_ID = "prod-d6g6488q9629891bd";
export const CLOUD_SERVICE = "fit-api";

// ============================================================
// ICP 备案信息（微信要求：小程序内必须展示备案号）
// ============================================================
// 备案号：在「我的」页面底部展示，点击可复制到剪贴板。
// 工信部备案查询系统：https://beian.miit.gov.cn/
// 注意：小程序内 web-view 只能加载自己业务域名下的页面，无法内联跳转工信部站点，
//       因此这里提供「复制备案号」的方式满足「可核验」要求。
// ⚠️ 上线前务必与「小程序后台 → 设置 → 基本设置」里的备案号逐字核对，
//    与工信部备案系统不一致会被拒审。这个值是手填的，改域名后记得同步。
export const ICP_NUMBER = "蜀ICP备2026052569号-1X";
export const ICP_QUERY_URL = "https://beian.miit.gov.cn/";
