/**
 * AI 对话流式传输（NDJSON over chunked HTTP）。
 *
 * - 微信小程序用 wx.request(enableChunked) + onChunkReceived 分块接收；
 *   跨 chunk 的 UTF-8 字节、行边界都在这里缓冲，上层只管收事件
 * - 事件协议（每行一个 JSON）：{type:"delta",text} → … →
 *   {type:"done",reply,followups} 或 {type:"error",code,detail}
 * - 老基础库 / 开发者工具不支持分块时自动降级：整段返回后一次性解析（无打字机，功能不变）
 * - 网络失败 / 超时文案与统一 request 层保持一致
 */
import { BASE_URL, clearToken, doLogin, getToken } from "@/api/request";

// 非 2xx 时用于解析错误体，限制上限避免长回答重复缓冲全文
const RAW_ERROR_LIMIT = 4096;

/**
 * 增量 UTF-8 解码器：chunk 可能把 3/4 字节的中文字符截成两半，必须跨 chunk 缓冲残字节。
 * （导出用于单元测试）
 */
export function createUtf8Decoder() {
  let pending = new Uint8Array(0);
  return {
    push(buffer) {
      const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
      let all = bytes;
      if (pending.length) {
        all = new Uint8Array(pending.length + bytes.length);
        all.set(pending);
        all.set(bytes, pending.length);
      }
      let out = "";
      let i = 0;
      while (i < all.length) {
        const b = all[i];
        if (b < 0x80) {
          out += String.fromCharCode(b);
          i += 1;
          continue;
        }
        let need;
        let code;
        if ((b & 0xe0) === 0xc0) {
          need = 1;
          code = b & 0x1f;
        } else if ((b & 0xf0) === 0xe0) {
          need = 2;
          code = b & 0x0f;
        } else if ((b & 0xf8) === 0xf0) {
          need = 3;
          code = b & 0x07;
        } else {
          out += "\ufffd"; // 非法首字节：替换后跳过
          i += 1;
          continue;
        }
        if (i + need >= all.length) break; // 序列不完整：留到下一 chunk
        let ok = true;
        for (let k = 1; k <= need; k++) {
          const c = all[i + k];
          if ((c & 0xc0) !== 0x80) {
            ok = false;
            break;
          }
          code = (code << 6) | (c & 0x3f);
        }
        if (!ok) {
          out += "\ufffd";
          i += 1;
          continue;
        }
        out += String.fromCodePoint(code);
        i += need + 1;
      }
      pending = all.slice(i);
      return out;
    },
  };
}

/**
 * NDJSON 行解析器：按 \n 切行、JSON.parse 后回调；行可能跨 push 被截断，这里缓冲。
 * 坏行（解析失败）直接跳过，保证单行异常不打断整段回答。（导出用于单元测试）
 */
export function createNdjsonReader(onEvent) {
  let buf = "";
  const emit = (line) => {
    if (!line.trim()) return;
    try {
      const evt = JSON.parse(line);
      if (evt && typeof evt === "object") onEvent(evt);
    } catch (e) {
      /* 坏行跳过：不影响后续事件 */
    }
  };
  return {
    push(text) {
      buf += text;
      let idx;
      while ((idx = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, idx).replace(/\r$/, "");
        buf = buf.slice(idx + 1);
        emit(line);
      }
    },
    flush() {
      const rest = buf.replace(/\r$/, "");
      buf = "";
      emit(rest);
    },
  };
}

function detailFromBody(body) {
  try {
    const data = JSON.parse(body);
    const detail = data && (data.detail || data.message);
    return typeof detail === "string" ? detail : "";
  } catch (e) {
    return "";
  }
}

/**
 * 发起流式对话。
 * @returns {{abort: Function}} abort 后不再触发任何回调（页面卸载时用）
 */
export function streamChat({ message, history, onDelta, onDone, onError }) {
  let settled = false;
  let aborted = false;
  let task = null;

  const finish = (fn, arg) => {
    if (settled || aborted) return;
    settled = true;
    fn(arg);
  };

  function start(canRetry) {
    if (settled || aborted) return;
    const token = getToken();
    if (!token) {
      if (!canRetry) {
        finish(onError, "登录状态已过期，请稍后重试");
        return;
      }
      doLogin()
        .then(() => start(false))
        .catch(() => finish(onError, "登录失败，请稍后重试"));
      return;
    }

    let usedChunks = false;
    let raw = ""; // 原始文本：仅保留前 RAW_ERROR_LIMIT 字节用于非 2xx 解析错误体

    const reader = createNdjsonReader((evt) => {
      if (settled || aborted) return;
      if (evt.type === "delta") {
        if (evt.text) onDelta(String(evt.text));
      } else if (evt.type === "done") {
        finish(onDone, {
          reply: String(evt.reply || ""),
          followups: Array.isArray(evt.followups) ? evt.followups : [],
        });
      } else if (evt.type === "error") {
        finish(onError, String(evt.detail || "这次没回答好，换个问法试试"));
      }
    });
    const decoder = createUtf8Decoder();

    const pushText = (text) => {
      if (!text || settled || aborted) return;
      if (raw.length < RAW_ERROR_LIMIT) {
        raw += text.slice(0, RAW_ERROR_LIMIT - raw.length);
      }
      reader.push(text);
    };

    const options = {
      url: BASE_URL + "/ai/chat/stream",
      method: "POST",
      data: { message, history },
      dataType: "text",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      // 流式整段上限：单条回答远用不到 60s，这里只兜「服务端挂死」
      timeout: 60000,
      enableChunked: true,
      success: (res) => {
        if (aborted || settled) return;
        const code = (res && res.statusCode) || 0;
        if (code === 401) {
          if (!canRetry) {
            finish(onError, "登录状态已过期，请稍后重试");
            return;
          }
          const currentToken = getToken();
          if (currentToken && currentToken !== token) {
            start(false);
            return;
          }
          clearToken();
          doLogin()
            .then(() => start(false))
            .catch(() => finish(onError, "登录失败，请稍后重试"));
          return;
        }
        if (code >= 400) {
          const body = res && typeof res.data === "string" && res.data ? res.data : raw;
          finish(onError, detailFromBody(body) || `请求失败（HTTP ${code}）`);
          return;
        }
        // 不支持分块的环境：整段返回后一次性解析（同一协议，只是没有打字机）
        if (!usedChunks && res && typeof res.data === "string" && res.data) {
          pushText(res.data);
        }
        reader.flush();
        finish(onError, "回答中断了，请重试"); // 没等到 done/error 就收尾 = 服务端中途断了
      },
      fail: (err) => {
        if (aborted || settled) return;
        const msg = (err && err.errMsg) || "";
        if (/timeout/i.test(msg)) finish(onError, "回复超时了，再问一次试试");
        else finish(onError, "网络连接失败，请检查网络后重试");
      },
    };

    const api = typeof wx !== "undefined" && wx.request ? wx : uni;
    try {
      task = api.request(options);
    } catch (e) {
      finish(onError, "网络连接失败，请检查网络后重试");
      return;
    }

    if (task && typeof task.onChunkReceived === "function") {
      task.onChunkReceived((res) => {
        if (aborted || settled) return;
        usedChunks = true;
        pushText(decoder.push(res.data));
      });
    }
  }

  start(true);

  return {
    abort() {
      aborted = true;
      try {
        if (task && task.abort) task.abort();
      } catch (e) {
        /* abort 失败不影响页面切换 */
      }
    },
  };
}
