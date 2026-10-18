<template>
  <view class="ai-page">
    <!-- 工具行：历史 / 新对话 -->
    <view class="ai-tools">
      <view class="tool-btn" aria-role="button" aria-label="历史对话" hover-class="tool-press" @click="openHistory">
        <AppIcon name="chat-history" size="44" color="var(--ink-2)" />
      </view>
      <view class="tool-btn tool-new" aria-role="button" aria-label="新对话" hover-class="tool-press" @click="newChat">
        <AppIcon name="chat-new" size="44" color="var(--brand-600)" />
      </view>
    </view>

    <scroll-view
      class="ai-scroll"
      :scroll-y="canScroll"
      enhanced
      :bounces="false"
      :show-scrollbar="false"
      :scroll-top="scrollTop"
      :scroll-with-animation="scrollAnim"
      @scroll="onChatScroll"
    >
      <view class="ai-scroll-content">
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
      </view>
    </scroll-view>

    <!-- 底部输入 dock（custom tabBar 之上） -->
    <view class="ai-dock">
      <view class="chip-row">
        <view class="chip" hover-class="chip-press" @click="quickRecord('food')">
          <AppIcon name="tools-kitchen-2" size="34" color="#B4622E" /><text>记饮食</text>
        </view>
        <view class="chip" hover-class="chip-press" @click="quickRecord('weight')">
          <AppIcon name="scale" size="34" color="#2E7A62" /><text>记体重</text>
        </view>
        <view class="chip" hover-class="chip-press" @click="quickRecord('water')">
          <AppIcon name="drop" size="34" color="#2E7F8D" /><text>记饮水</text>
        </view>
        <view class="chip" hover-class="chip-press" @click="quickRecord('exercise')">
          <AppIcon name="barbell" size="34" color="#3D6FBF" /><text>记运动</text>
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
        <button
          class="send-btn"
          :disabled="!canSend"
          :hover-class="canSend ? 'send-press' : 'none'"
          :aria-label="sending ? '正在回答' : '发送消息'"
          @click="onConfirm"
        >
          <AppIcon name="arrow-up" size="34" :color="canSend ? '#FFFFFF' : 'var(--ink-4)'" />
        </button>
      </view>
    </view>

    <!-- 历史对话左侧抽屉 -->
    <view class="ai-mask" :class="{ 'history-closing': historyClosing }" v-if="historySheet" @click="closeHistory" @touchmove.stop="noop">
      <view class="ai-sheet" @click.stop @touchmove.stop="noop">
        <view class="sheet-head">
          <text class="sheet-title">历史对话</text>
          <view class="sheet-close" hover-class="tool-press" @click="closeHistory">
            <AppIcon name="plus" size="32" color="var(--ink-2)" custom-class="close-ico" />
          </view>
        </view>
        <scroll-view class="sheet-body" scroll-y enhanced :bounces="false" :show-scrollbar="false">
          <view v-if="convos.length === 0" class="sheet-empty">
            <AppIcon name="history" size="56" color="var(--ink-4)" />
            <text class="empty-title">还没有历史对话</text>
            <text class="empty-hint">聊过的内容会保存在这里</text>
          </view>
          <view v-for="group in historyGroups" :key="group.label" class="history-group">
            <text class="group-title">{{ group.label }}</text>
            <view
              v-for="c in group.items"
              :key="c.id"
              class="convo-row"
              :class="{ 'convo-active': c.id === convoId }"
              hover-class="ask-press"
              @click="loadConvo(c)"
              @longpress="openConvoMenu(c)"
            >
              <text class="convo-title">{{ c.title }}</text>
              <text v-if="c.id === convoId" class="convo-current">当前</text>
            </view>
          </view>
        </scroll-view>
        <text v-if="convos.length" class="history-hint">长按对话可删除</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref, watch } from "vue";
import { onReady, onResize, onShow, onUnload } from "@dcloudio/uni-app";
import AppIcon from "@/components/AppIcon.vue";
import { aiApi } from "@/api";
import { syncTabBar, setTabBarHidden } from "@/utils/tabbar";
import { openRecord, RECORD_TAB } from "@/utils/record-intent";
import { addDays, fmt, today } from "@/utils/date";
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
const canSend = computed(() => !!input.value.trim() && !sending.value && enabled.value);
const configLoaded = ref(false);
const historySheet = ref(false);
const historyClosing = ref(false);
let historyCloseTimer = null;
const convos = ref([]);
const convoId = ref(null);
let suppressConvoTapUntil = 0;
const historyGroups = computed(() => {
  // 每次打开时重新计算日期，跨午夜也能正确分组。
  if (!historySheet.value) return [];
  const todayDate = today();
  const yesterday = addDays(todayDate, -1);
  const groups = [
    { label: "今天", items: [] },
    { label: "昨天", items: [] },
    { label: "更早", items: [] },
  ];
  const sorted = convos.value.slice().sort((a, b) => (Number(b.ts) || 0) - (Number(a.ts) || 0));
  for (const convo of sorted) {
    const date = fmt(new Date(Number(convo.ts) || 0));
    groups[date === todayDate ? 0 : date === yesterday ? 1 : 2].items.push(convo);
  }
  return groups.filter((group) => group.items.length);
});
let seq = 0;
let activeStream = null; // 当前流式任务（页面卸载时中止）

// ---------------- 滚动跟随 ----------------
// 规则：默认贴底自动跟随新内容；用户上滑查看历史时暂停跟随，滑回底部自动恢复。
const SCROLL_MAX = 999999;
const scrollTop = ref(0);
const scrollAnim = ref(true);
const autoStick = ref(true);
const canScroll = ref(false);
let scrollNudge = 0;
let viewportH = 0;
const instance = getCurrentInstance();

/** 三点提示只在「已发送、还没出第一段文本」时显示（流式气泡出现后由光标接手） */
const showTyping = computed(() => sending.value && !messages.value.some((m) => m.streaming));

function measureViewport() {
  const query = uni.createSelectorQuery().in(instance.proxy);
  query.select(".ai-scroll").boundingClientRect();
  query.select(".ai-scroll-content").boundingClientRect();
  query.exec((rects) => {
    const [viewport, content] = rects || [];
    if (!viewport || !content || !viewport.height) return;
    viewportH = viewport.height;
    canScroll.value = content.height > viewportH + 1;
    if (!canScroll.value) {
      scrollTop.value = 0;
      autoStick.value = true;
    } else {
      nextTick(() => followBottom(false));
    }
  });
}

// 消息逐字增长、切换历史或窗口尺寸变化后，按实际溢出情况启用滚动。
watch([messages, sending], () => nextTick(measureViewport), { deep: true, flush: "post" });
onResize(() => nextTick(measureViewport));

/** 滚到底：scroll-view 会把超范围的值收敛到底部，交替两个超界值保证每次都能触发 */
function scrollToBottom(smooth = false) {
  if (!canScroll.value) return;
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
  if (historyCloseTimer) clearTimeout(historyCloseTimer);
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
  if (!canSend.value) return;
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
  if (!convoId.value) convoId.value = `c${Date.now()}`;
  convos.value = convos.value.filter((c) => c.id !== convoId.value);
  convos.value.unshift({
    id: convoId.value,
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
  convoId.value = null;
  input.value = "";
  autoStick.value = true;
  if (historySheet.value) closeHistory();
}

function openHistory() {
  if (historyCloseTimer) clearTimeout(historyCloseTimer);
  historyClosing.value = false;
  historySheet.value = true;
  setTabBarHidden(true);
}

function closeHistory() {
  if (historyClosing.value) return;
  historyClosing.value = true;
  historyCloseTimer = setTimeout(() => {
    historySheet.value = false;
    historyClosing.value = false;
    historyCloseTimer = null;
    setTabBarHidden(false);
  }, 220);
}

function loadConvo(c) {
  if (sending.value || Date.now() < suppressConvoTapUntil) return;
  messages.value = (c.messages || []).slice();
  convoId.value = c.id;
  closeHistory();
  autoStick.value = true;
  scrollToBottom(true);
}

function openConvoMenu(c) {
  suppressConvoTapUntil = Date.now() + 600;
  if (sending.value && c.id === convoId.value) {
    uni.showToast({ title: "请等回答完成后再删除", icon: "none" });
    return;
  }
  uni.showActionSheet({
    itemList: ["删除对话"],
    itemColor: "#C45454",
    success: ({ tapIndex }) => {
      if (tapIndex === 0) deleteConvo(c.id);
    },
  });
}

function deleteConvo(id) {
  convos.value = convos.value.filter((c) => c.id !== id);
  if (convoId.value === id) {
    convoId.value = null;
    messages.value = [];
    input.value = "";
    autoStick.value = true;
  }
  saveConvs();
}
</script>

<style scoped>
.ai-page {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  /* custom tabBar 是覆盖层：留出它的高度 + 安全区 */
  padding-bottom: calc(104rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(104rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
  overflow: hidden;
}

/* ---------- 工具行 ---------- */
.ai-tools {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12rpx 32rpx 8rpx;
}
.tool-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 88rpx;
  height: 88rpx;
  border-radius: 24rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  box-sizing: border-box;
}
.tool-new {
  background: var(--color-weight-soft);
  border-color: transparent;
}
.tool-press {
  opacity: 0.6;
}

/* ---------- 滚动区 ---------- */
.ai-scroll {
  flex: 1 1 0;
  height: 0;
  min-height: 0;
  padding: 0 32rpx;
  box-sizing: border-box;
}
.ai-scroll-content {
  display: flex;
  flex-direction: column;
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
  border: 1rpx solid var(--line);
  border-radius: 30rpx;
  box-shadow: 0 4rpx 20rpx rgba(24, 33, 30, 0.035);
  margin: 8rpx 24rpx 16rpx;
  padding: 6rpx 14rpx 12rpx;
}
.chip-row {
  display: flex;
  gap: 8rpx;
  margin-bottom: 6rpx;
}
.chip {
  flex: 1;
  min-width: 0;
  min-height: 72rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  border-radius: 16rpx;
  color: var(--ink-2);
  font-size: 26rpx;
  font-weight: 550;
}
.chip text {
  font-size: 26rpx;
  white-space: nowrap;
}
.chip-press {
  opacity: 0.65;
}
.input-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
  background: var(--surface-2);
  border-radius: 22rpx;
  padding: 8rpx;
}
.input-field {
  flex: 1;
  min-width: 0;
  height: 64rpx;
  padding: 0 16rpx;
  font-size: 27rpx;
  color: var(--ink);
}
.input-ph {
  color: var(--ink-4);
}
.send-btn {
  width: 64rpx;
  height: 64rpx;
  border-radius: 18rpx;
  background: var(--brand-600);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  margin: 0;
  padding: 0;
  line-height: normal;
  transition: background-color 160ms ease;
}
.send-btn[disabled] {
  background: var(--line);
  color: var(--ink-4);
}
.send-press {
  background: var(--brand-press);
}

/* ---------- 历史左侧抽屉 ---------- */
.ai-mask {
  --history-mask: rgba(24, 33, 30, 0.18);
  position: fixed;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  z-index: 300;
  background: var(--history-mask);
  display: flex;
  align-items: stretch;
  justify-content: flex-start;
  animation: history-mask-in 220ms ease both;
}
.ai-sheet {
  width: 78%;
  max-width: 600rpx;
  height: 100%;
  background: var(--bg);
  border-right: 1rpx solid var(--line);
  padding: 24rpx 24rpx calc(24rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: history-drawer-in 220ms cubic-bezier(0.22, 1, 0.36, 1) both;
}
.history-closing {
  animation: history-mask-out 220ms ease both;
}
.history-closing .ai-sheet {
  animation: history-drawer-out 220ms ease both;
}
@keyframes history-mask-in {
  from { background: transparent; }
  to { background: var(--history-mask); }
}
@keyframes history-mask-out {
  from { background: var(--history-mask); }
  to { background: transparent; }
}
@keyframes history-drawer-in {
  from { transform: translateX(-100%); }
  to { transform: translateX(0); }
}
@keyframes history-drawer-out {
  from { transform: translateX(0); }
  to { transform: translateX(-100%); }
}
@media (prefers-reduced-motion: reduce) {
  .ai-mask,
  .ai-sheet,
  .history-closing,
  .history-closing .ai-sheet {
    animation-duration: 1ms;
  }
}
.sheet-head {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-left: 16rpx;
  margin-bottom: 20rpx;
}
.sheet-title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
}
.sheet-close {
  width: 72rpx;
  height: 72rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  transform: rotate(45deg);
}
.sheet-body {
  flex: 1;
  height: 0;
  min-height: 0;
}
.history-group {
  padding-top: 32rpx;
}
.group-title {
  display: block;
  padding: 0 20rpx 16rpx;
  color: var(--ink-3);
  font-size: 22rpx;
}
.sheet-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16rpx;
  padding: 80rpx 0;
  text-align: center;
  color: var(--ink-3);
}
.empty-title {
  margin-top: 8rpx;
  font-size: 26rpx;
}
.empty-hint {
  font-size: 22rpx;
  color: var(--ink-4);
}
.convo-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  min-height: 88rpx;
  padding: 0 20rpx;
  margin-bottom: 8rpx;
  border-radius: 16rpx;
}
.convo-active {
  background: var(--color-weight-soft);
}
.convo-title {
  flex: 1;
  min-width: 0;
  font-size: 27rpx;
  font-weight: 450;
  color: var(--ink);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.convo-active .convo-title {
  color: var(--brand-600);
  font-weight: 550;
}
.convo-current {
  flex: 0 0 auto;
  color: var(--brand-600);
  font-size: 20rpx;
}
.history-hint {
  flex: 0 0 auto;
  padding: 28rpx 16rpx 8rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}
</style>
