import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { test } from "node:test";

const source = readFileSync(new URL("../src/services/chat-stream.js", import.meta.url), "utf8");

/** 以 vm 加载模块（剥掉 import，注入桩），取纯函数与 streamChat 用于测试 */
function load(globals = {}) {
  const code = source.replace(/^import .*;$/gm, "");
  return vm.runInNewContext(
    code.replaceAll("export ", "") + "\n;({ createUtf8Decoder, createNdjsonReader, streamChat })",
    { console, ...globals }
  );
}

/** UTF-8 编码成普通字节数组（跨 realm 传 plain array，避免 TypedArray 实例判断差异） */
const bytes = (s) => Array.from(new TextEncoder().encode(s));

test("utf8 解码：中文字符跨 chunk 被截成两半也能还原", () => {
  const { createUtf8Decoder } = load();
  const d = createUtf8Decoder();
  const zh = bytes("中"); // 3 字节
  assert.equal(zh.length, 3);
  assert.equal(d.push(zh.slice(0, 1)), ""); // 半截字符：先缓存
  assert.equal(d.push(zh.slice(1)), "中");
  // 三字节字符切成 [1][1][1] 三个 chunk
  const d2 = createUtf8Decoder();
  assert.equal(d2.push(zh.slice(0, 1)), "");
  assert.equal(d2.push(zh.slice(1, 2)), "");
  assert.equal(d2.push(zh.slice(2)), "中");
});

test("utf8 解码：4 字节 emoji 跨 chunk + 混排文本", () => {
  const { createUtf8Decoder } = load();
  const d = createUtf8Decoder();
  const buf = bytes("A😀好b");
  assert.equal(d.push(buf.slice(0, 2)), "A"); // 'A' + emoji 的前 1 字节
  assert.equal(d.push(buf.slice(2, 6)), "😀"); // emoji 剩余 3 字节 + '好' 的前 2 字节
  assert.equal(d.push(buf.slice(6)), "好b");
});

test("utf8 解码：非法字节替换为 U+FFFD 且不中断后续", () => {
  const { createUtf8Decoder } = load();
  const d = createUtf8Decoder();
  // 0xFF 非法首字节，后面接正常 ASCII
  assert.equal(d.push([0xff, 0x41]), "\ufffdA");
});

test("ndjson：一行一个事件、跨 push 截断自行缓冲", () => {
  const { createNdjsonReader } = load();
  const got = [];
  const r = createNdjsonReader((e) => got.push(e));
  r.push('{"type":"delta","text":"你');
  assert.equal(got.length, 0); // 行还没结束：先缓冲，不发事件
  r.push('好"}\n{"type":"delta","text":"世界"}\n');
  r.push('{"type":"done","reply":"你好世界","followups":[]}');
  r.flush(); // 最后一行没有换行
  assert.equal(got.length, 3);
  assert.equal(got[0].text, "你好");
  assert.equal(got[1].text, "世界");
  assert.equal(got[2].type, "done");
});

test("ndjson：CRLF / 空行 / 坏行都不影响后续事件", () => {
  const { createNdjsonReader } = load();
  const got = [];
  const r = createNdjsonReader((e) => got.push(e));
  r.push('{"type":"delta","text":"a"}\r\n\nnot-json-line\n{"type":"delta","text":"b"}\n');
  assert.equal(got.length, 2);
  assert.equal(got[0].text, "a");
  assert.equal(got[1].text, "b");
});

test("端到端：逐字节切分也能完整还原 delta 与 done（含换行与中文）", () => {
  const { createUtf8Decoder, createNdjsonReader } = load();
  const payload =
    [
      { type: "delta", text: "你好，" },
      { type: "delta", text: "世界\n· 第二行" },
      { type: "done", reply: "你好，世界\n· 第二行", followups: ["然后呢？"] },
    ]
      .map((e) => JSON.stringify(e))
      .join("\n") + "\n";

  const all = bytes(payload);
  const deltas = [];
  let done = null;
  const decoder = createUtf8Decoder();
  const reader = createNdjsonReader((evt) => {
    if (evt.type === "delta") deltas.push(evt.text);
    if (evt.type === "done") done = evt;
  });
  for (let i = 0; i < all.length; i++) {
    reader.push(decoder.push(all.slice(i, i + 1))); // 最严苛：每次只喂 1 字节
  }
  reader.flush();

  assert.equal(deltas.join(""), "你好，世界\n· 第二行");
  assert.ok(done);
  assert.equal(done.reply, "你好，世界\n· 第二行");
  assert.deepEqual([...done.followups], ["然后呢？"]); // 跨 realm：先展开再比
});

test("streamChat：401 过期自动重登并重试一次，新 token 正常完成对话", async () => {
  let token = "expired-token";
  let clearCalls = 0;
  let loginCalls = 0;
  const authHeaders = [];
  const { streamChat } = load({
    BASE_URL: "https://api.example.com/api/v1",
    getToken: () => token,
    clearToken: () => {
      clearCalls += 1;
      token = "";
    },
    doLogin: async () => {
      loginCalls += 1;
      token = "fresh-token";
    },
    wx: {
      request(opts) {
        authHeaders.push(opts.header.Authorization);
        if (authHeaders.length === 1) {
          queueMicrotask(() => opts.success({ statusCode: 401, data: '{"detail":"Unauthorized"}' }));
        } else {
          queueMicrotask(() =>
            opts.success({
              statusCode: 200,
              data: '{"type":"delta","text":"续登成功"}\n{"type":"done","reply":"续登成功","followups":[]}\n',
            })
          );
        }
        return { abort() {} };
      },
    },
  });

  const deltas = [];
  const result = await new Promise((resolve, reject) => {
    streamChat({
      message: "你好",
      history: [],
      onDelta: (t) => deltas.push(t),
      onDone: resolve,
      onError: (e) => reject(new Error(e)),
    });
  });

  assert.equal(clearCalls, 1);
  assert.equal(loginCalls, 1);
  assert.deepEqual(authHeaders, ["Bearer expired-token", "Bearer fresh-token"]);
  assert.equal(deltas.join(""), "续登成功");
  assert.equal(result.reply, "续登成功");
});
