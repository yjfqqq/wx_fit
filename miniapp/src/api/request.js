/**
 * 统一请求封装（所有请求直达正式后端，地址见 ../config 的 BASE_URL）
 * - 自动带 token
 * - 401 时清掉本地 token 并重新走登录
 * - 统一错误提示
 *
 * 正式环境：https://api.kglog.cn（微信小程序后台需配 request 合法域名）。
 * 登录：wx.login 拿临时 code → 后端 code2session 换 openid，
 * AppSecret 只存在服务端，前端不保存任何密钥。
 */
import { BASE_URL } from "../config";

// token 过期时，所有并发请求共享同一个「重新登录」Promise。
// 之前用布尔锁，第一个请求去登录、其余的直接 reject("未登录")，
// 首页同时发好几个请求时会大面积失败。
let loginPromise = null;

export function doLogin() {
  if (!loginPromise) {
    loginPromise = performLogin().finally(() => {
      loginPromise = null;
    });
  }
  return loginPromise;
}

export function getToken() {
  return uni.getStorageSync("token") || "";
}

export function setToken(token) {
  uni.setStorageSync("token", token);
}

export function clearToken() {
  uni.removeStorageSync("token");
}

function toast(msg) {
  uni.showToast({ title: msg, icon: "none", duration: 2000 });
}

/** GET 查询参数：剔除空值，避免后端把空串当非法布尔/数字解析（如 steps_authorized=""） */
function queryOf(data) {
  if (!data) return undefined;
  const entries = Object.entries(data).filter(
    ([, value]) => value !== undefined && value !== null && value !== ""
  );
  return entries.length ? Object.fromEntries(entries) : undefined;
}

// 客户端超时 20s：覆盖服务端 AI 最长耗时（视觉识别 12s）+ 网络余量
const TIMEOUT_MS = 20000;

async function request(method, url, data = {}, _retry = true) {
  // 首次登录和过期重登共用同一个任务，业务接口不能抢在登录完成前发出。
  if (loginPromise) await loginPromise;
  if (!getToken()) await doLogin();
  return new Promise((resolve, reject) => {
    const token = getToken();
    uni.request({
      url: BASE_URL + url,
      method,
      // GET 时 data 由 uni 自动拼成 query string；先剔除空值
      data: method === "GET" ? queryOf(data) : data,
      timeout: TIMEOUT_MS,
      header: {
        "Content-Type": "application/json",
        Authorization: token ? `Bearer ${token}` : "",
      },
      success: (res) => {
        const status = res.statusCode;
        if (status === 401) {
          // 二次请求仍 401 就直接失败，避免无限重登循环
          if (!_retry) return reject(new Error("未登录"));
          const currentToken = getToken();
          // 旧请求的 401 可能在其他请求已完成重登后才到达，直接用新凭证重试。
          if (currentToken && currentToken !== token) {
            request(method, url, data, false).then(resolve, reject);
            return;
          }
          clearToken();
          doLogin()
            .then(() => request(method, url, data, false))
            .then(resolve)
            .catch(() => reject(new Error("登录失败")));
          return;
        }

        if (status >= 200 && status < 300) {
          return resolve(res.data);
        }

        const detail = res.data && (res.data.detail || res.data.message);
        if (detail) toast(typeof detail === "string" ? detail : "请求失败");
        reject(new Error(detail || `HTTP ${status}`));
      },
      fail: (err) => {
        toast("网络连接失败，请检查网络后重试");
        reject(err);
      },
    });
  });
}

/** 微信静默登录：wx.login 拿 code → 后端 code2session 换 openid 与 token */
function performLogin() {
  return new Promise((resolve, reject) => {
    uni.login({
      provider: "weixin",
      success: (loginRes) => {
        if (!loginRes || !loginRes.code) {
          reject(new Error("微信登录失败：未拿到 code"));
          return;
        }
        uni.request({
          url: BASE_URL + "/auth/login",
          method: "POST",
          data: { code: loginRes.code },
          timeout: TIMEOUT_MS,
          header: { "Content-Type": "application/json" },
          success: (res) => {
            if (
              res.statusCode >= 200 &&
              res.statusCode < 300 &&
              res.data &&
              res.data.token
            ) {
              setToken(res.data.token);
              resolve(res.data);
              return;
            }
            const detail = res.data && (res.data.detail || res.data.message);
            reject(new Error(detail || `登录接口异常（HTTP ${res.statusCode}）`));
          },
          fail: reject,
        });
      },
      fail: (err) => reject(new Error((err && err.errMsg) || "微信登录调用失败")),
    });
  });
}

/** 上传文件（微信头像等）到后端，返回解析后的 JSON */
function uploadFile(url, filePath, name = "file") {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: BASE_URL + url,
      filePath,
      name,
      header: { Authorization: getToken() ? `Bearer ${getToken()}` : "" },
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          try {
            resolve(JSON.parse(res.data));
          } catch (e) {
            resolve(res.data);
          }
        } else {
          let msg = "上传失败";
          try {
            const d = JSON.parse(res.data);
            msg = d.detail || d.message || msg;
          } catch (e) {
            /* ignore */
          }
          toast(typeof msg === "string" ? msg : "上传失败");
          reject(new Error(msg));
        }
      },
      fail: (err) => {
        toast("网络连接失败，请检查网络后重试");
        reject(err);
      },
    });
  });
}

export const http = {
  get: (url, data) => request("GET", url, data),
  post: (url, data) => request("POST", url, data),
  put: (url, data) => request("PUT", url, data),
  del: (url) => request("DELETE", url),
};

export { BASE_URL, toast, uploadFile };
