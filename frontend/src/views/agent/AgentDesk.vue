<template>
  <div class="cs-app-bg">
    <div class="cs-shell">
      <header class="cs-topbar">
        <div class="cs-brand">
          <div class="cs-brand-mark"><el-icon><Headset /></el-icon></div>
          <div class="cs-brand-text">
            <strong>客服工作台</strong>
            <span>{{ auth.username }} · 队列每 5 秒自动刷新</span>
          </div>
        </div>
        <div class="actions">
          <el-button type="primary" round @click="load">
            <el-icon class="btn-ico"><Refresh /></el-icon>
            立即刷新
          </el-button>
          <el-button round @click="logout">退出</el-button>
        </div>
      </header>

      <el-row :gutter="18">
        <el-col :span="8">
          <el-card class="cs-panel" shadow="never" header="待接入（转人工）">
            <el-empty v-if="!waiting.length" description="暂无排队客户" :image-size="80" />
            <div v-for="c in waiting" :key="c.id" class="queue-card">
              <div class="queue-head">
                <span class="q-id">#{{ c.id }}</span>
                <el-tag type="warning" size="small" effect="dark">待接入</el-tag>
              </div>
              <div class="muted">客户 ID {{ c.customer_id }}</div>
              <div class="muted">{{ labelProduct(c.product_type) }} · {{ labelIssue(c.issue_type) }}</div>
              <el-button size="small" type="primary" round class="claim-btn" @click="claim(c.id)">立即接入</el-button>
            </div>
          </el-card>
          <el-card class="cs-panel side-list" shadow="never" header="我的会话">
            <el-scrollbar height="260px">
              <div
                v-for="c in mine"
                :key="c.id"
                class="cs-list-item"
                :class="{ active: c.id === convId }"
                @click="openConv(c.id)"
              >
                <span>#{{ c.id }}</span>
                <el-tag :type="statusTag(c.status)" size="small">{{ statusText(c.status) }}</el-tag>
              </div>
              <el-empty v-if="!mine.length" description="暂无" :image-size="56" />
            </el-scrollbar>
          </el-card>
        </el-col>
        <el-col :span="16">
          <el-card v-if="!convId" class="cs-panel cs-empty-state" shadow="never">
            <el-icon class="cs-empty-icon"><ChatLineSquare /></el-icon>
            <p>从左侧待接入列表接入客户，或选择已有会话</p>
          </el-card>
          <el-card v-else class="cs-panel chat-card" shadow="never">
            <template #header>
              <div class="chat-head">
                <span>会话 #{{ convId }}</span>
                <el-divider direction="vertical" />
                <span>{{ labelProduct(detail?.product_type) }}</span>
                <el-tag class="status-chip" :type="statusTag(detail?.status || '')" size="small" round>
                  {{ statusText(detail?.status || "") }}
                </el-tag>
                <el-button type="primary" link class="detail-btn" @click="openWorkspace">会话详情 / 概览</el-button>
              </div>
            </template>
            <el-scrollbar ref="scrollRef" height="460px" class="msgs">
              <div v-for="m in detail?.messages" :key="m.id" :class="['bubble', m.role]">
                <div class="meta">{{ roleName(m.role) }} · {{ fmtMsgTime(m.created_at) }}</div>
                <div class="text">{{ m.content }}</div>
              </div>
            </el-scrollbar>
            <div v-if="detail?.status === 'human_chatting'" class="input-row">
              <el-input
                v-model="draft"
                type="textarea"
                :rows="2"
                placeholder="输入回复"
                @keydown.enter.exact.prevent="send"
              />
              <el-button type="primary" :disabled="!draft.trim()" @click="send">发送</el-button>
            </div>
            <div class="row-actions">
              <el-button v-if="canAgentClose" type="danger" plain :loading="closing" @click="closeConv">
                <el-icon class="btn-ico"><CircleClose /></el-icon>
                结束会话
              </el-button>
              <el-text v-else-if="detail?.status === 'ai_chatting'" type="info" size="small">
                客户仍在智能客服阶段，结束会话由客户操作
              </el-text>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-drawer v-model="workspaceVisible" title="会话详情与概览" size="420px" destroy-on-close>
        <template v-if="workspace">
          <el-descriptions :column="1" border size="small" class="desc-block">
            <template #title>客户信息</template>
            <el-descriptions-item label="用户名">{{ workspace.customer.username }}</el-descriptions-item>
            <el-descriptions-item label="姓名">{{ workspace.customer.full_name || "—" }}</el-descriptions-item>
            <el-descriptions-item label="联系电话">{{ workspace.customer.phone || "—" }}</el-descriptions-item>
          </el-descriptions>
          <el-descriptions :column="1" border size="small" class="desc-block">
            <template #title>接待客服</template>
            <el-descriptions-item label="状态">
              {{ workspace.agent_user ? workspace.agent_user.agent_display_name || workspace.agent_user.username : "未接入" }}
            </el-descriptions-item>
            <el-descriptions-item v-if="workspace.agent_user" label="电话">{{ workspace.agent_user.phone || "—" }}</el-descriptions-item>
          </el-descriptions>
          <div class="summary-block">
            <div class="summary-title">会话概览（仅人工接待中可编辑）</div>
            <el-input
              v-model="summaryDraft"
              type="textarea"
              :rows="6"
              placeholder="记录处理要点、处理结果等，将同步至管理端"
              :disabled="!canEditSummary"
            />
            <el-button
              type="primary"
              class="save-summary"
              :disabled="!canEditSummary"
              @click="saveSummary"
            >
              保存概览
            </el-button>
          </div>
        </template>
      </el-drawer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Headset, Refresh, ChatLineSquare, CircleClose } from "@element-plus/icons-vue";
import { http, wsBaseUrl } from "@/api/http";
import { useAuthStore } from "@/stores/auth";
import { apiErrorMessage } from "@/utils/apiError";

interface Msg {
  id: number;
  role: string;
  content: string;
  created_at: string;
}
interface Conv {
  id: number;
  customer_id: number;
  product_type: string;
  issue_type: string;
  status: string;
  messages?: Msg[];
}
interface Party {
  id: number;
  username: string;
  full_name: string | null;
  phone: string | null;
  role: string;
  agent_display_name: string | null;
}
interface Workspace {
  id: number;
  customer: Party;
  agent_user: Party | null;
  summary: string | null;
  status: string;
  messages: Msg[];
}

const auth = useAuthStore();
const router = useRouter();
const waiting = ref<Conv[]>([]);
const mine = ref<Conv[]>([]);
const convId = ref<number | null>(null);
const detail = ref<Conv | null>(null);
const draft = ref("");
const products = ref<{ value: string; label: string }[]>([]);
const issues = ref<{ value: string; label: string }[]>([]);
const scrollRef = ref();
const closing = ref(false);
const workspaceVisible = ref(false);
const workspace = ref<Workspace | null>(null);
const summaryDraft = ref("");
let socket: WebSocket | null = null;
let agentSocket: WebSocket | null = null;
let pollTimer: ReturnType<typeof setInterval> | null = null;

const canAgentClose = computed(() => {
  const s = detail.value?.status;
  if (s === "closed") return false;
  return s === "human_chatting" || s === "waiting_agent";
});

const canEditSummary = computed(() => detail.value?.status === "human_chatting");

function fmtMsgTime(iso: string) {
  try {
    const d = new Date(iso);
    return d.toLocaleString("zh-CN", {
      timeZone: "Asia/Shanghai",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  } catch {
    return iso;
  }
}

function labelProduct(v?: string) {
  return products.value.find((p) => p.value === v)?.label || v || "";
}
function labelIssue(v?: string) {
  return issues.value.find((p) => p.value === v)?.label || v || "";
}
function statusText(s: string) {
  const map: Record<string, string> = {
    ai_chatting: "智能",
    waiting_agent: "待接入",
    human_chatting: "人工",
    closed: "结束",
  };
  return map[s] || s;
}
function statusTag(s: string): "primary" | "success" | "warning" | "info" | "danger" {
  const m: Record<string, "primary" | "success" | "warning" | "info" | "danger"> = {
    ai_chatting: "primary",
    waiting_agent: "warning",
    human_chatting: "success",
    closed: "info",
  };
  return m[s] || "info";
}
function roleName(r: string) {
  const map: Record<string, string> = {
    customer: "客户",
    ai: "智能客服",
    agent: "我",
    system: "系统",
  };
  return map[r] || r;
}

async function loadMeta() {
  const { data } = await http.get("/meta/enums");
  products.value = data.products;
  issues.value = data.issues;
}

async function load() {
  const [w, m] = await Promise.all([
    http.get<Conv[]>("/conversations/waiting"),
    http.get<Conv[]>("/conversations/me"),
  ]);
  waiting.value = w.data;
  mine.value = m.data;
}

async function claim(id: number) {
  try {
    await http.post(`/conversations/${id}/claim`);
    ElMessage.success("已接入");
    await load();
    await openConv(id);
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "接入失败"));
  }
}

async function refreshDetail() {
  if (!convId.value) return;
  try {
    const { data } = await http.get<Conv>(`/conversations/${convId.value}`);
    detail.value = data;
  } catch {
    /* ignore */
  }
}

async function openConv(id: number) {
  convId.value = id;
  const { data } = await http.get<Conv>(`/conversations/${id}`);
  detail.value = data;
  workspaceVisible.value = false;
  connectWs(id);
  nextTick(scrollBottom);
}

async function openWorkspace() {
  if (!convId.value) return;
  try {
    const { data } = await http.get<Workspace>(`/conversations/${convId.value}/workspace`);
    workspace.value = data;
    summaryDraft.value = data.summary || "";
    workspaceVisible.value = true;
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "加载详情失败"));
  }
}

async function saveSummary() {
  if (!convId.value) return;
  try {
    const { data } = await http.patch<Workspace>(`/conversations/${convId.value}/summary`, {
      summary: summaryDraft.value,
    });
    workspace.value = data;
    ElMessage.success("概览已保存");
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "保存失败"));
  }
}

function connectWs(id: number) {
  socket?.close();
  const base = wsBaseUrl();
  const t = auth.token || "";
  socket = new WebSocket(`${base}/ws/conversation/${id}?token=${encodeURIComponent(t)}`);
  socket.onmessage = (ev) => {
    const payload = JSON.parse(ev.data);
    if (payload.type === "message" && detail.value?.id === id) {
      // 检查消息是否已存在（防止重复）
      const exists = detail.value.messages?.some(m => m.id === payload.message.id);
      if (!exists) {
        detail.value.messages = [...(detail.value.messages || []), payload.message];
        nextTick(scrollBottom);
      }
    }
    if (payload.type === "claimed" || payload.type === "closed" || payload.type === "reopened") {
      load();
      if (detail.value?.id === id) void refreshDetail();
      if (workspaceVisible.value && workspace.value?.id === id) void openWorkspace();
    }
  };
}

function connectAgentFeed() {
  agentSocket?.close();
  const base = wsBaseUrl();
  const t = auth.token || "";
  agentSocket = new WebSocket(`${base}/ws/agent/events?token=${encodeURIComponent(t)}`);
  agentSocket.onmessage = (ev) => {
    try {
      const p = JSON.parse(ev.data);
      if (p.type === "agent_refresh" || p.type === "transfer_request") {
        load();
      }
    } catch {
      load();
    }
  };
}

async function send() {
  const id = convId.value;
  const text = draft.value.trim();
  if (!id || !text) return;
  draft.value = "";
  try {
    await http.post(`/conversations/${id}/messages`, { content: text });
    // 不在这里添加消息，等WebSocket推送来添加，避免重复
  } catch (e) {
    draft.value = text;
    ElMessage.error(apiErrorMessage(e, "发送失败"));
  }
}

async function closeConv() {
  if (!convId.value) return;
  try {
    await ElMessageBox.confirm(
      "结束后客户将无法继续发消息。待接入队列中的会话也可由此关闭。确定结束？",
      "结束会话",
      { type: "warning", confirmButtonText: "确定", cancelButtonText: "取消" },
    );
  } catch {
    return;
  }
  closing.value = true;
  try {
    await http.post(`/conversations/${convId.value}/close`);
    ElMessage.success("会话已结束");
    await load();
    await refreshDetail();
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "结束会话失败"));
  } finally {
    closing.value = false;
  }
}

function scrollBottom() {
  scrollRef.value?.setScrollTop?.(1e9);
}

function logout() {
  auth.logout();
  router.push("/login");
}

onMounted(async () => {
  await loadMeta();
  await load();
  connectAgentFeed();
  pollTimer = setInterval(() => {
    load();
  }, 5000);
});

onUnmounted(() => {
  socket?.close();
  agentSocket?.close();
  if (pollTimer) clearInterval(pollTimer);
});
</script>

<style scoped>
.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.btn-ico {
  margin-right: 4px;
}
.queue-card {
  border: 1px solid rgba(230, 162, 60, 0.35);
  background: linear-gradient(135deg, rgba(255, 248, 235, 0.9), #fff);
  border-radius: 12px;
  padding: 14px;
  margin-bottom: 12px;
}
.queue-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.q-id {
  font-weight: 700;
  color: #1c2b3a;
}
.muted {
  color: #909399;
  font-size: 13px;
  margin: 2px 0;
}
.claim-btn {
  margin-top: 10px;
}
.side-list {
  margin-top: 16px;
}
.chat-card {
  min-height: 520px;
}
.chat-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.status-chip {
  margin-left: 0;
}
.detail-btn {
  margin-left: auto;
}
.bubble {
  margin-bottom: 14px;
  max-width: 90%;
}
.bubble.agent {
  margin-left: auto;
  text-align: right;
}
.text {
  display: inline-block;
  padding: 10px 14px;
  border-radius: 12px;
  white-space: pre-wrap;
  background: #f0f4f8;
  border: 1px solid rgba(26, 95, 180, 0.08);
}
.bubble.agent .text {
  background: linear-gradient(135deg, #3584e4, #1a5fb4);
  color: #fff;
  border: none;
}
.bubble.system .text {
  background: linear-gradient(135deg, #fff9e6 0%, #fff3cd 100%);
  border: 1px solid #e6c35c;
  color: #5c4a00;
}
.meta {
  font-size: 12px;
  color: #909399;
}
.input-row {
  display: flex;
  gap: 10px;
  margin-top: 16px;
  align-items: flex-end;
}
.row-actions {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed rgba(26, 95, 180, 0.15);
}
.desc-block {
  margin-bottom: 16px;
}
.summary-block {
  margin-top: 8px;
}
.summary-title {
  font-weight: 600;
  margin-bottom: 8px;
  color: #303133;
}
.save-summary {
  margin-top: 10px;
}
</style>
