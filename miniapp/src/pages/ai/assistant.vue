<template>
  <view class="ai-page">
    <!-- 工具行：历史 / 新对话（原生导航条只留标题） -->
    <view class="ai-tools">
      <view class="tool-btn" hover-class="tool-press" @click="openHistory">
        <AppIcon name="history" size="34" color="var(--ink-2)" />
        <text>历史</text>
      </view>
      <view class="tool-btn" hover-class="tool-press" @click="newChat">
        <AppIcon name="plus" size="34" color="var(--ink-2)" />
        <text>新对话</text>
      </view>
    </view>

    <scroll-view
      class="ai-scroll"
      scroll-y
      :scroll-top="scrollTop"
      :scroll-with-animation="scrollAnim"
      @scroll="onChatScroll"
    >
      <!-- 问题引导：渐变面板（仅空对话时展示） -->
      <view class="ask-panel" v-if="messages.length === 0">
        <view class="ask-title">你可以这样问</view>
        <view
          v-for="(q, i) in quickQuestions"
          :key="i"
          class="ask-row"
          hover-class="ask-press"
          @click="send(q)"
        >{{ q }}</view>
      </view>

      <!-- 对话流 -->
      <view class="chat-list" v-if="messages.length">
        <template v-for="(m, i) in messages" :key="m.id">
          <!-- 用户：浅绿气泡右对齐 -->
          <view class="msg-user" v-if="m.role === 'user'">
            <view class="u-bubble">{{ m.text }}</view>
            <text class="msg-time">{{ m.time }}</text>
          </view>
          <!-- AI：白卡片，无署名 -->
          <view class="msg-ai" v-else>
            <view class="a-body">{{ m.text }}<text v-if="m.streaming" class="caret">▍</text></view>
            <view class="follow" v-if="m.followups && m.followups.length">
              <view
                v-for="(f, j) in m.followups"
                :key="j"
                class="follow-pill"
                hover-class="pill-press"
                @click="send(f)"
              >{{ f }}</view>
            </view>
          </view>
        </template>

        <!-- 回答中：白卡 + 三点（首段文本到达后由流式气泡接手） -->
        <view class="msg-ai typing-card" v-if="showTyping">
          <view class="typing">
            <text class="dot d1"></text><text class="dot d2"></text><text class="dot d3"></text>
          </view>
        </view>
      </view>
      <view class="scroll-pad"></view>
    </scroll-view>

    <!-- 底部输入 dock（custom tabBar 之上） -->
    <view class="ai-dock">
      <view class="chip-row">
        <view class="chip c-food" hover-class="chip-press" @click="quickRecord('food')">
          <AppIcon name="tools-kitchen-2" size="28" color="#B4622E" /><text>记饮食</text>
        </view>
        <view class="chip c-weight" hover-class="chip-press" @click="quickRecord('weight')">
          <AppIcon name="scale" size="28" color="#2E7A62" /><text>记体重</text>
        </view>
        <view class="chip c-water" hover-class="chip-press" @click="quickRecord('water')">
          <AppIcon name="drop" size="28" color="#2E7F8D" /><text>记饮水</text>
        </view>
        <view class="chip c-exercise" hover-class="chip-press" @click="quickRecord('exercise')">
          <AppIcon name="barbell" size="28" color="#3D6FBF" /><text>记运动</text>
        </view>
      </view>
      <view class="input-row">
        <input
          class="input-field"
          v-model="input"
          placeholder="问问你的减重问题…"
          placeholder-class="input-ph"
          confirm-type="send"
          :maxlength="500"
          :disabled="sending"
          @confirm="onConfirm"
        />
        <view class="send-btn" hover-class="send-press" @click="onConfirm">
          <AppIcon name="arrow-up" size="40" color="#FFFFFF" />
        </view>
      </view>
    </view>

    <!-- 历史对话弹层 -->
    <view class="ai-mask" v-if="historySheet" @click="closeHistory" @touchmove.stop="noop">
      <view class="ai-sheet" @click.stop @touchmove.stop="noop">
        <view class="sheet-head">
          <text class="sheet-title">历史对话</text>
          <view class="sheet-close" hover-class="tool-press" @click="closeHistory">
            <AppIcon name="plus" size="32" color="var(--ink-2)" custom-class="close-ico" />
          </view>
        </view>
        <scroll-view class="sheet-body" scroll-y>
          <view v-if="convos.length === 0" class="sheet-empty">还没有历史对话</view>
          <view
            v-for="c in convos"
            :key="c.id"
            class="convo-row"
            hover-class="ask-press"
            @click="loadConvo(c)"
          >
            <view class="convo-main">
              <text class="convo-title">{{ c.title }}</text>
              <text class="convo-time">{{ c.timeText }}</text>
            </view>
            <view class="convo-del" hover-class="tool-press" @click.stop="deleteConvo(c.id)">
              <AppIcon name="trash" size="32" color="var(--danger)" />
            </view>
          </view>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, ref } from "vue";
import { onReady, onShow, onUnload } from "@dcloudio/uni-app";
import AppIcon from "@/components/AppIcon.vue";
import { aiApi } from "@/api";
import { syncTabBar, setTabBarHidden } from "@/utils/tabbar";
import { openRecord, RECORD_TAB } from "@/utils/record-intent";
import { today } from "@/utils/date";
import { addWaterCup } from "@/utils/water-log";
import { streamChat } from "@/services/chat-stream";

const CONVO_KEY = "fit_ai_conversations_v1";
const CONVO_MAX = 20;
const MSG_MAX = 40;
const HISTORY_TURNS = 8;

const quickQuestions = [
  "我这两天为什么体重下降变慢了？",
  "今晚还能吃多少热量？",
  "今天运动量够不够？",
  "最近容易饿，该怎么调整饮食？",
];

const messages = ref([]);
const input = ref("");
const sending = ref(false);
const enabled = ref(true);
const configLoaded = ref(false);
const historySheet = ref(false);
const convos = ref([]);
let convoId = null;
let seq = 0;
let activeStream = null; // 当前流式任务（页面卸载时中止）

// ---------------- 滚动跟随 ----------------
// 规则：默认贴底自动跟随新内容；用户上滑查看历史时暂停跟随，滑回底部自动恢复。
const SCROLL_MAX = 999999;
const scrollTop = ref(0);
const scrollAnim = ref(true);
const autoStick = ref(true);
let scrollNudge = 0;
let viewportH = 0;
const instance = getCurrentInstance();

/** 三点提示只在「已发送、还没出第一段文本」时显示（流式气泡出现后由光标接手） */
const showTyping = computed(() => sending.value && !messages.value.some((m) => m.streaming));

function measureViewport() {
  uni
    .createSelectorQuery()
    .in(instance.proxy)
    .select(".ai-scroll")
    .boundingClientRect((r) => {
      if (r && r.height) viewportH = r.height;
    })
    .exec();
}

/** 滚到底：scroll-view 会把超范围的值收敛到底部，交替两个超界值保证每次都能触发 */
function scrollToBottom(smooth = false) {
  scrollAnim.value = !!smooth;
  scrollNudge = scrollNudge === SCROLL_MAX ? SCROLL_MAX - 1000 : SCROLL_MAX;
  scrollTop.value = scrollNudge;
}

/** 新内容到达时的跟随：仅在用户贴着底部时滚动（上滑看历史时不打扰） */
function followBottom(smooth = false) {
  if (autoStick.value) scrollToBottom(smooth);
}

function onChatScroll(e) {
  const d = e.detail || {};
  if (!viewportH) return;
  const distance = (d.scrollHeight || 0) - (d.scrollTop || 0) - viewportH;
  autoStick.value = distance < 60; // 距底 60px 内视为「贴底」
}

onShow(() => {
  syncTabBar("pages/ai/assistant");
  loadConvs();
  measureViewport();
  if (!configLoaded.value) {
    configLoaded.value = true;
    aiApi
      .chatConfig()
      .then((res) => {
        enabled.value = !!res.enabled;
      })
      .catch(() => {
        /* 拉不到配置按未开通处理，发消息时会给提示 */
        enabled.value = false;
      });
  }
});

onReady(() => measureViewport());

onUnload(() => {
  // 页面销毁：中止未完成的流，避免回调写入已卸载的页面
  if (activeStream) {
    activeStream.abort();
    activeStream = null;
  }
});

function noop() {}

function nowTime() {
  const d = new Date();
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

// ---------------- 发送（流式 + 打字机） ----------------
function onConfirm() {
  const text = (input.value || "").trim();
  if (text) send(text);
}

function send(text) {
  const content = (text || "").trim();
  if (!content) return;
  if (sending.value) return;
  if (!enabled.value) {
    uni.showToast({ title: "AI 助手暂未开通，可先手动记录", icon: "none" });
    return;
  }
  input.value = "";
  messages.value.push({
    id: `m${++seq}`,
    role: "user",
    text: content,
    time: nowTime(),
  });
  sending.value = true;
  autoStick.value = true; // 主动发问 → 回到贴底跟随
  scrollToBottom(true);

  const history = messages.value
    .filter((m) => m.role === "user" || (m.role === "ai" && m.text))
    .slice(-HISTORY_TURNS - 1, -1)
    .map((m) => ({ role: m.role === "ai" ? "assistant" : "user", content: m.text }));

  // ---- 打字机：网络按段到达，这里再按节奏逐字上屏，避免整段闪现 ----
  let aiMsg = null; // 流式气泡（首段文本到达时创建；存代理对象保证响应式）
  let pending = ""; // 已到达、待展示的文本缓冲
  let streamEnded = false; // 流已结束（等缓冲排空后收尾）
  let finalPayload = null; // done 事件负载（权威全文 + 追问）
  let timer = null;

  const ensureAiMsg = () => {
    if (!aiMsg) {
      messages.value.push({
        id: `m${++seq}`,
        role: "ai",
        text: "",
        followups: [],
        streaming: true,
        time: nowTime(),
      });
      aiMsg = messages.value[messages.value.length - 1];
    }
    return aiMsg;
  };

  const stopTimer = () => {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  };

  const finishStream = () => {
    stopTimer();
    if (finalPayload && finalPayload.reply && !aiMsg) {
      // 没有收到任何增量（理论不出现，兜底）：整段落卡
      messages.value.push({
        id: `m${++seq}`,
        role: "ai",
        text: finalPayload.reply,
        followups: finalPayload.followups || [],
        streaming: false,
        time: nowTime(),
      });
      saveConversation();
    } else if (aiMsg) {
      aiMsg.streaming = false;
      if (finalPayload) {
        // 以服务端全文为准（已 trim），避免增量拼接的边角差异
        if (finalPayload.reply) aiMsg.text = finalPayload.reply;
        aiMsg.followups = finalPayload.followups || [];
      }
      saveConversation();
    }
    sending.value = false;
    followBottom(false);
  };

  const tick = () => {
    if (!pending) {
      if (streamEnded) finishStream();
      return;
    }
    // 积压越多吐得越快：既有打字机的节奏，又不会在大段到达时明显滞后
    const step = Math.max(1, Math.ceil(pending.length / 6));
    ensureAiMsg().text += pending.slice(0, step);
    pending = pending.slice(step);
    followBottom(false);
    if (!pending && streamEnded) finishStream();
  };

  const startTimer = () => {
    if (!timer) timer = setInterval(tick, 40);
  };

  activeStream = streamChat({
    message: content,
    history,
    onDelta: (t) => {
      pending += t;
      ensureAiMsg();
      startTimer();
    },
    onDone: (payload) => {
      activeStream = null;
      finalPayload = payload;
      streamEnded = true;
      if (!timer && !pending) finishStream(); // 极端兜底：没有增量时直接收尾
    },
    onError: (detail) => {
      activeStream = null;
      streamEnded = true;
      if (aiMsg) {
        // 保留已生成内容（含还没展示完的缓冲），不留半截悬念
        aiMsg.text += pending;
        pending = "";
        aiMsg.streaming = false;
        if (aiMsg.text) saveConversation();
      }
      stopTimer();
      sending.value = false;
      followBottom(false);
      if (detail) uni.showToast({ title: detail, icon: "none", duration: 2000 });
    },
  });
}

// ---------------- 快捷记录 ----------------
function quickRecord(kind) {
  if (kind === "water") {
    const ml = addWaterCup();
    uni.showToast({ title: ml ? `已记录 ${ml}ml` : "记录失败，请到首页重试", icon: "none" });
    return;
  }
  const tabMap = { weight: RECORD_TAB.weight, food: RECORD_TAB.food, exercise: RECORD_TAB.exercise };
  openRecord(today(), tabMap[kind]);
}

// ---------------- 历史对话 ----------------
function loadConvs() {
  try {
    const raw = uni.getStorageSync(CONVO_KEY);
    convos.value = Array.isArray(raw) ? raw : [];
  } catch (e) {
    convos.value = [];
  }
}

function saveConvs() {
  try {
    uni.setStorageSync(CONVO_KEY, convos.value.slice(0, CONVO_MAX));
  } catch (e) {
    /* 存储失败不阻断聊天 */
  }
}

function saveConversation() {
  const msgs = messages.value.filter((m) => m.role === "user" || m.text);
  if (msgs.length === 0) return;
  const firstUser = msgs.find((m) => m.role === "user");
  if (!firstUser) return;
  const title = firstUser.text.length > 20 ? `${firstUser.text.slice(0, 20)}…` : firstUser.text;
  if (!convoId) convoId = `c${Date.now()}`;
  convos.value = convos.value.filter((c) => c.id !== convoId);
  convos.value.unshift({
    id: convoId,
    ts: Date.now(),
    timeText: nowTime(),
    title,
    messages: msgs.slice(-MSG_MAX).map((m) => ({ ...m, followups: m.followups || [] })),
  });
  saveConvs();
}

function newChat() {
  if (sending.value) return;
  messages.value = [];
  convoId = null;
  autoStick.value = true;
}

function openHistory() {
  historySheet.value = true;
  setTabBarHidden(true);
}

function closeHistory() {
  historySheet.value = false;
  setTabBarHidden(false);
}

function loadConvo(c) {
  if (sending.value) return;
  messages.value = (c.messages || []).slice();
  convoId = c.id;
  closeHistory();
  autoStick.value = true;
  scrollToBottom(true);
}

function deleteConvo(id) {
  convos.value = convos.value.filter((c) => c.id !== id);
  if (convoId === id) convoId = null;
  saveConvs();
}
</script>

<style scoped>
.ai-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--bg);
  /* custom tabBar 是覆盖层：留出它的高度 + 安全区 */
  padding-bottom: calc(140rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(140rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
}

/* ---------- 工具行 ---------- */
.ai-tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12rpx 32rpx 0;
}
.tool-btn {
  display: flex;
  align-items: center;
  gap: 8rpx;
  min-height: 88rpx;
  padding: 0 8rpx;
  font-size: 25rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.tool-press {
  opacity: 0.6;
}

/* ---------- 滚动区 ---------- */
.ai-scroll {
  flex: 1;
  min-height: 0;
  padding: 0 32rpx;
  box-sizing: border-box;
}
.scroll-pad {
  height: 24rpx;
}

/* ---------- 问题引导面板 ---------- */
.ask-panel {
  margin-top: 20rpx;
  border-radius: 40rpx;
  padding: 28rpx 24rpx 24rpx;
  background: linear-gradient(180deg, var(--color-ai-soft) 0%, var(--color-water-soft) 100%);
}
.ask-title {
  padding: 4rpx 12rpx 22rpx;
  font-size: 30rpx;
  font-weight: 760;
  background: linear-gradient(90deg, var(--color-ai), var(--color-exercise));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.ask-row {
  min-height: 96rpx;
  display: flex;
  align-items: center;
  padding: 0 32rpx;
  background: var(--surface);
  border-radius: 28rpx;
  font-size: 28rpx;
  font-weight: 540;
  color: var(--ink);
  margin-bottom: 20rpx;
  box-shadow: 0 4rpx 16rpx rgba(24, 33, 30, 0.03);
}
.ask-row:last-child {
  margin-bottom: 4rpx;
}
.ask-press {
  opacity: 0.7;
}

/* ---------- 对话流 ---------- */
.chat-list {
  display: flex;
  flex-direction: column;
  gap: 32rpx;
  padding-top: 28rpx;
}
.msg-user {
  align-self: flex-end;
  max-width: 80%;
}
.u-bubble {
  background: var(--color-primary-soft);
  color: var(--ink);
  border-radius: 36rpx 36rpx 10rpx 36rpx;
  padding: 22rpx 28rpx;
  font-size: 29rpx;
  line-height: 1.6;
  font-weight: 520;
  white-space: pre-wrap;
  word-break: break-all;
}
.msg-time {
  display: block;
  margin-top: 10rpx;
  text-align: right;
  font-size: 20rpx;
  color: var(--ink-4);
}
.msg-ai {
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 36rpx;
  padding: 26rpx 32rpx 30rpx;
  max-width: 88%;
  box-shadow: 0 8rpx 32rpx rgba(24, 33, 30, 0.04);
}
.a-body {
  font-size: 29rpx;
  line-height: 1.75;
  color: var(--ink-2);
  white-space: pre-wrap;
  word-break: break-all;
}
/* 流式回答光标：随打字机闪烁 */
.caret {
  font-size: 26rpx;
  color: var(--color-ai);
  opacity: 0.75;
  animation: ai-caret 1s steps(2, start) infinite;
}
@keyframes ai-caret {
  50% {
    opacity: 0.15;
  }
}
@media (prefers-reduced-motion: reduce) {
  .caret {
    animation: none;
  }
}
.follow {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  margin-top: 24rpx;
}
.follow-pill {
  min-height: 64rpx;
  display: inline-flex;
  align-items: center;
  padding: 0 26rpx;
  border-radius: 999rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  font-size: 24rpx;
  color: var(--ink-2);
  font-weight: 520;
}
.pill-press {
  opacity: 0.6;
}

/* ---------- 回答中三点 ---------- */
.typing-card {
  padding: 30rpx 32rpx;
}
.typing {
  display: flex;
  align-items: center;
  gap: 12rpx;
  height: 40rpx;
}
.dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: var(--ink-4);
  animation: ai-blink 1.2s ease-in-out infinite;
}
.dot.d2 {
  animation-delay: 0.2s;
}
.dot.d3 {
  animation-delay: 0.4s;
}
@keyframes ai-blink {
  0%,
  60%,
  100% {
    opacity: 0.35;
  }
  30% {
    opacity: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .dot {
    animation: none;
    opacity: 0.6;
  }
}

/* ---------- 输入 dock ---------- */
.ai-dock {
  flex: 0 0 auto;
  background: var(--surface);
  border-top: 1rpx solid var(--line);
  box-shadow: 0 -8rpx 24rpx rgba(24, 33, 30, 0.06);
  padding: 20rpx 28rpx 20rpx;
}
.chip-row {
  display: flex;
  gap: 16rpx;
  margin-bottom: 20rpx;
}
.chip {
  flex: 1;
  min-width: 0;
  min-height: 68rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  border-radius: 999rpx;
  font-size: 24rpx;
  font-weight: 620;
}
.chip text {
  font-size: 24rpx;
}
.chip-press {
  opacity: 0.65;
}
.chip.c-food {
  background: var(--color-food-soft);
  color: #b4622e;
}
.chip.c-weight {
  background: var(--color-weight-soft);
  color: #2e7a62;
}
.chip.c-water {
  background: var(--color-water-soft);
  color: #2e7f8d;
}
.chip.c-exercise {
  background: var(--color-exercise-soft);
  color: #3d6fbf;
}
.input-row {
  display: flex;
  align-items: center;
  gap: 20rpx;
}
.input-field {
  flex: 1;
  min-width: 0;
  height: 84rpx;
  border-radius: 999rpx;
  background: var(--surface-2);
  padding: 0 32rpx;
  font-size: 27rpx;
  color: var(--ink);
}
.input-ph {
  color: var(--ink-4);
}
.send-btn {
  width: 84rpx;
  height: 84rpx;
  border-radius: 50%;
  background: var(--brand-600);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
}
.send-press {
  background: var(--brand-press);
}

/* ---------- 历史弹层 ---------- */
.ai-mask {
  position: fixed;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  z-index: 300;
  background: var(--mask);
  display: flex;
  align-items: flex-end;
}
.ai-sheet {
  width: 100%;
  background: var(--surface);
  border-radius: 44rpx 44rpx 0 0;
  padding: 32rpx 32rpx calc(32rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  max-height: 70vh;
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8rpx;
}
.sheet-title {
  font-size: 32rpx;
  font-weight: 720;
  color: var(--ink);
}
.sheet-close {
  width: 88rpx;
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  transform: rotate(45deg);
}
.sheet-body {
  flex: 1;
  min-height: 0;
}
.sheet-empty {
  padding: 80rpx 0;
  text-align: center;
  font-size: 26rpx;
  color: var(--ink-3);
}
.convo-row {
  display: flex;
  align-items: center;
  min-height: 108rpx;
  border-bottom: 1rpx solid var(--line);
}
.convo-row:last-child {
  border-bottom: 0;
}
.convo-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}
.convo-title {
  font-size: 28rpx;
  font-weight: 560;
  color: var(--ink);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.convo-time {
  font-size: 22rpx;
  color: var(--ink-3);
}
.convo-del {
  width: 88rpx;
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
}
</style>
