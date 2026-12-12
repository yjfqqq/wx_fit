<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="AI 助手" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="ai-page">
    <!-- 顶部工具栏：历史对话 / 新对话 -->
    <view class="ai-tools">
      <view class="tool-pill" aria-role="button" aria-label="历史对话" hover-class="tool-press" @click="openHistory">
        <AppIcon name="chat-history" size="30" color="var(--ink-2)" />
        <text class="tool-txt">历史</text>
      </view>
      <view class="tool-pill tool-new" aria-role="button" aria-label="新对话" hover-class="tool-press" @click="newChat">
        <AppIcon name="chat-new" size="30" color="var(--brand-700)" />
        <text class="tool-txt new">新对话</text>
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
        <!-- 空态欢迎头 + 问题引导卡 -->
        <view class="welcome-wrap" v-if="messages.length === 0">
          <view class="welcome-hero">
            <view class="ai-avatar-lg">
              <AppIcon name="sparkles" size="42" color="var(--on-brand)" />
            </view>
            <text class="welcome-title">你的减重 AI 助手</text>
            <text class="welcome-sub">结合你的体重、饮食与运动记录，随时为你解答</text>
          </view>

          <view class="ask-panel">
            <view class="ask-head">
              <view class="icon-badge ai-bg">
                <AppIcon name="bulb" size="30" color="var(--icon-ai)" />
              </view>
              <text class="ask-title">你可以这样问</text>
            </view>
            <view
              v-for="(q, i) in quickQuestions"
              :key="i"
              class="ask-row"
              hover-class="ask-press"
              @click="send(q)"
            >
              <text class="ask-q">{{ q }}</text>
              <AppIcon name="chevron-right" size="24" color="var(--ink-4)" />
            </view>
          </view>
        </view>

        <!-- 对话流 -->
        <view class="chat-list" v-if="messages.length">
          <template v-for="(m, i) in messages" :key="m.id">
            <!-- 用户：品牌绿渐变气泡右对齐 -->
            <view class="msg-user" v-if="m.role === 'user'">
              <view class="u-bubble">{{ m.text }}</view>
              <text class="msg-time num">{{ m.time }}</text>
            </view>
            <!-- AI：精致白卡 + 轻量 AI 标识头 -->
            <view class="msg-ai" v-else>
              <view class="ai-card-head">
                <view class="ai-mini-badge">
                  <AppIcon name="sparkles" size="20" color="var(--icon-ai)" />
                </view>
                <text class="ai-card-name">AI 助手</text>
                <text v-if="m.time" class="ai-card-time num">{{ m.time }}</text>
              </view>
              <view class="a-body">{{ m.text }}<text v-if="m.streaming" class="caret">▍</text></view>
              <view class="follow" v-if="m.followups && m.followups.length">
                <view
                  v-for="(f, j) in m.followups"
                  :key="j"
                  class="follow-pill"
                  hover-class="pill-press"
                  @click="send(f)"
                >
                  <text class="follow-txt">{{ f }}</text>
                  <AppIcon name="chevron-right" size="22" color="var(--brand-600)" />
                </view>
              </view>
            </view>
          </template>

          <!-- 回答中：白卡 + 轻盈跳动三点 -->
          <view class="msg-ai typing-card" v-if="showTyping">
            <view class="ai-card-head">
              <view class="ai-mini-badge">
                <AppIcon name="sparkles" size="20" color="var(--icon-ai)" />
              </view>
              <text class="ai-card-name">AI 正在思考</text>
            </view>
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
        <view class="chip chip-food" hover-class="chip-press" @click="quickRecord('food')">
          <AppIcon name="tools-kitchen-2" size="26" color="var(--icon-food)" />
          <text>记饮食</text>
        </view>
        <view class="chip chip-weight" hover-class="chip-press" @click="quickRecord('weight')">
          <AppIcon name="scale" size="26" color="var(--icon-weight)" />
          <text>记体重</text>
        </view>
        <view class="chip chip-water" hover-class="chip-press" @click="quickRecord('water')">
          <AppIcon name="drop" size="26" color="var(--icon-water)" />
          <text>记饮水</text>
        </view>
        <view class="chip chip-exercise" hover-class="chip-press" @click="quickRecord('exercise')">
          <AppIcon name="barbell" size="26" color="var(--icon-exercise)" />
          <text>记运动</text>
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
          <AppIcon name="arrow-up" size="32" :color="canSend ? '#FFFFFF' : 'var(--ink-4)'" />
        </button>
      </view>
    </view>

    <!-- 历史对话左侧抽屉 -->
    <view class="ai-mask" :class="{ 'history-closing': historyClosing }" v-if="historySheet" @click="closeHistory" @touchmove.stop="noop">
      <view class="ai-sheet" @click.stop @touchmove.stop="noop">
        <view class="sheet-head">
          <view class="sheet-title-group">
            <view class="icon-badge weight-bg sm-badge">
              <AppIcon name="history" size="28" color="var(--brand)" />
            </view>
            <text class="sheet-title">历史对话</text>
            <text v-if="convos.length" class="sheet-count num">{{ convos.length }}</text>
          </view>
          <view class="sheet-close" hover-class="tool-press" @click="closeHistory">
            <AppIcon name="plus" size="26" color="var(--ink-2)" custom-class="close-ico" />
          </view>
        </view>

        <!-- 抽屉内一键开启新对话 -->
        <view class="drawer-new-btn" hover-class="tool-press" @click="newChat">
          <AppIcon name="plus" size="26" color="#FFFFFF" />
          <text>开启新对话</text>
        </view>

        <scroll-view class="sheet-body" scroll-y enhanced :bounces="false" :show-scrollbar="false">
          <view v-if="convos.length === 0" class="sheet-empty">
            <view class="empty-ico-halo">
              <AppIcon name="sparkles" size="46" color="var(--brand)" />
            </view>
            <text class="empty-title">还没有历史对话</text>
            <text class="empty-hint">和 AI 聊过的内容会自动保存在这里</text>
          </view>
          <view v-for="group in historyGroups" :key="group.label" class="history-group">
            <view class="group-head">
              <text class="group-title">{{ group.label }}</text>
              <text class="group-cnt num">{{ group.items.length }}</text>
            </view>
            <view
              v-for="c in group.items"
              :key="c.id"
              class="convo-row"
              :class="{ 'convo-active': c.id === convoId }"
              hover-class="ask-press"
              @click="loadConvo(c)"
              @longpress="openConvoMenu(c)"
            >
              <view class="convo-ico" :class="{ on: c.id === convoId }">
                <AppIcon
                  name="sparkles"
                  size="24"
                  :color="c.id === convoId ? 'var(--brand-700)' : 'var(--ink-3)'"
                />
              </view>
              <view class="convo-main">
                <text class="convo-title">{{ c.title }}</text>
                <view class="convo-meta">
                  <text v-if="c.timeText" class="convo-time num">{{ c.timeText }}</text>
                  <text class="convo-turns num">{{ c.messages ? Math.max(1, Math.ceil(c.messages.length / 2)) : 1 }} 轮对话</text>
                  <text v-if="c.id === convoId" class="convo-current">当前</text>
                </view>
              </view>
              <view class="convo-del hit" aria-label="删除对话" @click.stop="openConvoMenu(c)">
                <AppIcon name="trash" size="24" color="var(--ink-4)" />
              </view>
            </view>
          </view>
          <view class="sheet-scroll-pad" />
        </scroll-view>

        <view v-if="convos.length" class="sheet-foot">
          <text class="history-hint num">本地保存最近 {{ convos.length }} 段对话</text>
        </view>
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
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  /* custom tabBar 通栏覆盖层（高度 116rpx + 安全区），留足间距避免遮挡输入框 */
  padding-bottom: calc(122rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(122rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
  overflow: hidden;
}
.num {
  font-variant-numeric: tabular-nums;
}

/* 通用卡片图标徽章（与首页/记录页 100% 同源） */
.icon-badge {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-sizing: border-box;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.icon-badge.sm-badge {
  width: 46rpx;
  height: 46rpx;
  border-radius: 14rpx;
}
.icon-badge.ai-bg {
  background: linear-gradient(145deg, #eeeaff 0%, #f8f6ff 100%);
  border: 1rpx solid rgba(139, 124, 246, 0.18);
}
.icon-badge.weight-bg {
  background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.14);
}

/* ---------- 顶部工具栏（磨砂胶囊按钮） ---------- */
.ai-tools {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14rpx 28rpx 10rpx;
}
.tool-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  height: 66rpx;
  padding: 0 24rpx;
  border-radius: 999rpx;
  background: rgba(255, 255, 255, 0.88);
  border: 1rpx solid rgba(24, 33, 30, 0.05);
  box-shadow: 0 4rpx 14rpx rgba(24, 33, 30, 0.045);
  box-sizing: border-box;
}
.tool-new {
  background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
  border-color: rgba(49, 164, 124, 0.18);
}
.tool-txt {
  font-size: 25rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.tool-txt.new {
  color: var(--brand-700);
}
.tool-press {
  opacity: 0.72;
  transform: scale(0.96);
}

/* ---------- 滚动区 ---------- */
.ai-scroll {
  flex: 1 1 0;
  height: 0;
  min-height: 0;
  padding: 0 28rpx;
  box-sizing: border-box;
}
.ai-scroll-content {
  display: flex;
  flex-direction: column;
}
.scroll-pad {
  height: 24rpx;
}

/* ---------- 空态欢迎头 + 问题引导卡 ---------- */
.welcome-wrap {
  display: flex;
  flex-direction: column;
  padding-top: 20rpx;
}
.welcome-hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 18rpx 16rpx 34rpx;
}
.ai-avatar-lg {
  width: 84rpx;
  height: 84rpx;
  border-radius: 28rpx;
  background: linear-gradient(135deg, #35b488 0%, #5b8def 55%, #8b7cf6 100%);
  box-shadow: 0 12rpx 28rpx rgba(91, 141, 239, 0.26);
  display: flex;
  align-items: center;
  justify-content: center;
}
.welcome-title {
  margin-top: 22rpx;
  font-size: 34rpx;
  font-weight: 700;
  letter-spacing: -0.3rpx;
  color: var(--ink);
  line-height: 1.3;
}
.welcome-sub {
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 400;
  color: var(--ink-3);
  line-height: 1.45;
}

.ask-panel {
  border-radius: 32rpx;
  padding: 28rpx 26rpx 24rpx;
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.ask-head {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 22rpx;
}
.ask-title {
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.2rpx;
  color: var(--ink);
}
.ask-row {
  min-height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  padding: 16rpx 24rpx;
  background: #f6f9f8;
  border: 1rpx solid rgba(24, 33, 30, 0.03);
  border-radius: 22rpx;
  margin-bottom: 14rpx;
  box-sizing: border-box;
  transition: opacity 140ms ease;
}
.ask-row:last-child {
  margin-bottom: 0;
}
.ask-q {
  flex: 1;
  min-width: 0;
  font-size: 27rpx;
  font-weight: 500;
  color: var(--ink);
  line-height: 1.4;
}
.ask-press {
  opacity: 0.72;
}

/* ---------- 对话流 ---------- */
.chat-list {
  display: flex;
  flex-direction: column;
  gap: 28rpx;
  padding-top: 20rpx;
}
.msg-user {
  align-self: flex-end;
  max-width: 82%;
}
.u-bubble {
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: #ffffff;
  border-radius: 28rpx 28rpx 8rpx 28rpx;
  padding: 20rpx 26rpx;
  font-size: 28rpx;
  line-height: 1.6;
  font-weight: 500;
  box-shadow: 0 8rpx 22rpx rgba(49, 164, 124, 0.22);
  white-space: pre-wrap;
  word-break: break-all;
}
.msg-time {
  display: block;
  margin-top: 8rpx;
  text-align: right;
  font-size: 22rpx;
  color: var(--ink-3);
}
.msg-ai {
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.04);
  border-radius: 28rpx 28rpx 28rpx 10rpx;
  padding: 24rpx 28rpx 26rpx;
  max-width: 92%;
  box-shadow: 0 8rpx 26rpx rgba(24, 33, 30, 0.045);
}
.ai-card-head {
  display: flex;
  align-items: center;
  gap: 10rpx;
  margin-bottom: 14rpx;
}
.ai-mini-badge {
  width: 34rpx;
  height: 34rpx;
  border-radius: 50%;
  background: linear-gradient(145deg, #eeeaff 0%, #f8f6ff 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.ai-card-name {
  font-size: 23rpx;
  font-weight: 600;
  color: var(--ink-3);
}
.ai-card-time {
  margin-left: auto;
  font-size: 22rpx;
  color: var(--ink-4);
}
.a-body {
  font-size: 28rpx;
  line-height: 1.72;
  color: var(--ink);
  white-space: pre-wrap;
  word-break: break-all;
}
/* 流式回答光标：随打字机闪烁 */
.caret {
  font-size: 26rpx;
  color: var(--color-ai);
  opacity: 0.78;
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
  gap: 12rpx;
  margin-top: 22rpx;
  padding-top: 18rpx;
  border-top: 1rpx solid var(--line);
}
.follow-pill {
  min-height: 60rpx;
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  padding: 8rpx 22rpx;
  border-radius: 999rpx;
  background: #f4faf7;
  border: 1rpx solid rgba(49, 164, 124, 0.16);
  box-sizing: border-box;
}
.follow-txt {
  font-size: 24rpx;
  color: var(--brand-700);
  font-weight: 500;
}
.pill-press {
  opacity: 0.65;
}

/* ---------- 回答中三点 ---------- */
.typing-card {
  padding: 22rpx 28rpx 24rpx;
}
.typing {
  display: flex;
  align-items: center;
  gap: 12rpx;
  height: 36rpx;
}
.dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: var(--color-ai);
  animation: ai-blink 1.2s ease-in-out infinite;
}
.dot.d2 {
  background: var(--color-exercise);
  animation-delay: 0.2s;
}
.dot.d3 {
  background: var(--brand);
  animation-delay: 0.4s;
}
@keyframes ai-blink {
  0%,
  60%,
  100% {
    opacity: 0.3;
    transform: translateY(0);
  }
  30% {
    opacity: 1;
    transform: translateY(-4rpx);
  }
}
@media (prefers-reduced-motion: reduce) {
  .dot {
    animation: none;
    opacity: 0.6;
  }
}

/* ---------- 底部快捷记录 + 输入 dock ---------- */
.ai-dock {
  flex: 0 0 auto;
  margin: 8rpx 24rpx 14rpx;
  display: flex;
  flex-direction: column;
  gap: 12rpx;
}
.chip-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10rpx;
}
.chip {
  min-width: 0;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  border-radius: 999rpx;
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.045);
  box-shadow: 0 4rpx 12rpx rgba(24, 33, 30, 0.035);
  box-sizing: border-box;
}
.chip.chip-food {
  background: linear-gradient(145deg, #fff3ea 0%, #ffffff 100%);
  border-color: rgba(245, 155, 97, 0.2);
}
.chip.chip-weight {
  background: linear-gradient(145deg, #eaf8f2 0%, #ffffff 100%);
  border-color: rgba(49, 164, 124, 0.18);
}
.chip.chip-water {
  background: linear-gradient(145deg, #eaf8fa 0%, #ffffff 100%);
  border-color: rgba(72, 183, 200, 0.2);
}
.chip.chip-exercise {
  background: linear-gradient(145deg, #edf4fe 0%, #ffffff 100%);
  border-color: rgba(98, 157, 242, 0.2);
}
.chip text {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
  white-space: nowrap;
}
.chip-press {
  opacity: 0.72;
  transform: scale(0.96);
}
.input-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.06);
  border-radius: 30rpx;
  padding: 10rpx 10rpx 10rpx 22rpx;
  box-shadow: 0 8rpx 26rpx rgba(24, 33, 30, 0.055);
}
.input-field {
  flex: 1;
  min-width: 0;
  height: 68rpx;
  padding: 0 6rpx;
  font-size: 28rpx;
  color: var(--ink);
}
.input-ph {
  color: var(--ink-3);
}
.send-btn {
  width: 68rpx;
  height: 68rpx;
  border-radius: 22rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  box-shadow: 0 6rpx 16rpx rgba(49, 164, 124, 0.28);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 auto;
  margin: 0;
  padding: 0;
  line-height: normal;
  transition: opacity 160ms ease, transform 160ms ease;
}
.send-btn[disabled] {
  background: var(--color-surface-soft);
  box-shadow: none;
  color: var(--ink-4);
}
.send-press {
  opacity: 0.85;
  transform: scale(0.95);
}

/* ---------- 历史左侧抽屉（柔底卡片化列表 + 新对话快捷按钮） ---------- */
.ai-mask {
  --history-mask: rgba(24, 33, 30, 0.42);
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
  width: 82%;
  max-width: 620rpx;
  height: 100%;
  background: linear-gradient(180deg, #e9f6f0 0%, #f4f7f6 180rpx, #f4f7f6 100%);
  border-radius: 0 36rpx 36rpx 0;
  padding: 32rpx 24rpx calc(24rpx + constant(safe-area-inset-bottom));
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 16rpx 0 48rpx rgba(24, 33, 30, 0.16);
  animation: history-drawer-in 240ms cubic-bezier(0.22, 1, 0.36, 1) both;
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
  padding: 0 4rpx 22rpx;
}
.sheet-title-group {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.sheet-title {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
}
.sheet-count {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--brand-700);
  background: rgba(255, 255, 255, 0.85);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
  padding: 2rpx 14rpx;
  border-radius: 999rpx;
}
.sheet-close {
  width: 58rpx;
  height: 58rpx;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.88);
  border: 1rpx solid rgba(24, 33, 30, 0.05);
  box-shadow: 0 4rpx 12rpx rgba(24, 33, 30, 0.05);
  display: flex;
  align-items: center;
  justify-content: center;
  transform: rotate(45deg);
  flex-shrink: 0;
}
.drawer-new-btn {
  flex: 0 0 auto;
  height: 78rpx;
  border-radius: 24rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: #ffffff;
  font-size: 27rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  margin-bottom: 12rpx;
  box-shadow: 0 10rpx 22rpx rgba(49, 164, 124, 0.24);
}
.sheet-body {
  flex: 1;
  height: 0;
  min-height: 0;
}
.sheet-scroll-pad {
  height: 16rpx;
}
.history-group {
  padding-top: 22rpx;
}
.group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 8rpx 12rpx;
}
.group-title {
  color: var(--ink-3);
  font-size: 23rpx;
  font-weight: 600;
}
.group-cnt {
  color: var(--ink-4);
  font-size: 22rpx;
  font-weight: 500;
}
.sheet-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
  padding: 108rpx 24rpx;
  text-align: center;
}
.empty-ico-halo {
  width: 104rpx;
  height: 104rpx;
  border-radius: 32rpx;
  background: linear-gradient(145deg, #dff6ec 0%, #ffffff 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.14);
  box-shadow: 0 8rpx 24rpx rgba(49, 164, 124, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
}
.empty-title {
  margin-top: 10rpx;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.empty-hint {
  font-size: 24rpx;
  color: var(--ink-3);
}
.convo-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx 18rpx 20rpx 20rpx;
  margin-bottom: 12rpx;
  border-radius: 24rpx;
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.04);
  box-shadow: 0 4rpx 14rpx rgba(24, 33, 30, 0.035);
  box-sizing: border-box;
}
.convo-active {
  background: linear-gradient(145deg, #eefaf5 0%, #ffffff 100%);
  border-color: rgba(49, 164, 124, 0.28);
  box-shadow: 0 6rpx 18rpx rgba(49, 164, 124, 0.1);
}
.convo-ico {
  width: 48rpx;
  height: 48rpx;
  border-radius: 15rpx;
  background: #f4f7f6;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.convo-ico.on {
  background: var(--color-primary-soft);
}
.convo-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}
.convo-title {
  font-size: 27rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.35;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.convo-active .convo-title {
  color: var(--brand-700);
}
.convo-meta {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.convo-time,
.convo-turns {
  font-size: 22rpx;
  color: var(--ink-3);
  font-weight: 400;
}
.convo-current {
  color: var(--brand-700);
  background: var(--color-primary-soft);
  padding: 2rpx 12rpx;
  border-radius: 999rpx;
  font-size: 20rpx;
  font-weight: 600;
}
.convo-del {
  width: 50rpx;
  height: 50rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.sheet-foot {
  flex: 0 0 auto;
  padding: 18rpx 8rpx 4rpx;
  border-top: 1rpx solid rgba(24, 33, 30, 0.06);
  text-align: center;
}
.history-hint {
  font-size: 22rpx;
  color: var(--ink-3);
}
</style>
