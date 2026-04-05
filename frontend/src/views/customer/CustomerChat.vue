<template>
  <div class="cs-app-bg">
    <div class="cs-shell">
      <el-carousel
        v-if="carouselSlides.length"
        height="200px"
        indicator-position="outside"
        :interval="4500"
        arrow="hover"
        class="hero-carousel"
      >
        <el-carousel-item v-for="img in carouselSlides" :key="img.id">
          <el-image :src="img.url" fit="cover" class="hero-img" />
        </el-carousel-item>
      </el-carousel>

      <header class="cs-topbar">
        <div class="cs-brand">
          <div class="cs-brand-mark"><el-icon><ChatDotRound /></el-icon></div>
          <div class="cs-brand-text">
            <strong>客户服务中心</strong>
            <span>您好，{{ auth.username }}</span>
          </div>
        </div>
        <div class="actions">
          <el-button type="primary" round @click="showStart = true">
            <el-icon class="btn-ico"><Plus /></el-icon>
            发起新咨询
          </el-button>
          <el-button
            v-if="convId && closed"
            type="warning"
            round
            :loading="reopening"
            @click="reopenConv"
          >
            <el-icon class="btn-ico"><RefreshRight /></el-icon>
            本会话再次对话
          </el-button>
          <el-button
            v-if="convId && !closed"
            type="danger"
            plain
            round
            :loading="closing"
            @click="closeConv"
          >
            <el-icon class="btn-ico"><CircleClose /></el-icon>
            结束对话
          </el-button>
          <el-button v-if="convId && closed && !rated" type="success" round @click="showRate = true">
            <el-icon class="btn-ico"><Star /></el-icon>
            评价服务
          </el-button>
          <el-button round @click="logout">退出</el-button>
        </div>
      </header>

      <el-row :gutter="18" class="main-row">
        <el-col :span="6">
          <el-card class="cs-panel side-card" shadow="never" header="我的会话">
            <el-scrollbar height="calc(100vh - 320px)">
              <div
                v-for="c in list"
                :key="c.id"
                class="cs-list-item"
                :class="{ active: c.id === convId }"
                @click="openConv(c.id)"
              >
                <div>
                  <div class="item-title">#{{ c.id }} {{ labelProduct(c.product_type) }}</div>
                  <div class="item-sub">{{ labelIssue(c.issue_type) }}</div>
                </div>
                <el-tag :type="statusTag(c.status)" size="small" effect="light">{{ statusText(c.status) }}</el-tag>
              </div>
              <el-empty v-if="!list.length" description="暂无会话" :image-size="72" />
            </el-scrollbar>
          </el-card>
        </el-col>
        <el-col :span="18">
          <el-card v-if="!convId" class="cs-panel cs-empty-state" shadow="never">
            <el-icon class="cs-empty-icon"><ChatLineRound /></el-icon>
            <p>请选择左侧会话，或点击「发起新咨询」</p>
            <el-button type="primary" round @click="showStart = true">发起新咨询</el-button>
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
              </div>
            </template>
            <el-scrollbar ref="scrollRef" height="440px" class="msgs">
              <div v-for="m in detail?.messages" :key="m.id" :class="['bubble', m.role]">
                <div class="meta">{{ roleName(m.role) }} · {{ fmtMsgTime(m.created_at) }}</div>
                <div class="text">{{ m.content }}</div>
              </div>
              <div v-if="isWaitingForReply" class="bubble ai loading">
                <div class="meta">{{ detail?.status === 'ai_chatting' ? '智能客服' : '客服' }} · 正在输入...</div>
                <div class="text loading-text">
                  <span class="loading-dots">
                    <span>.</span><span>.</span><span>.</span>
                  </span>
                  {{ detail?.status === 'ai_chatting' ? 'AI正在思考中' : '客服正在回复中' }}
                </div>
              </div>
            </el-scrollbar>
            <div v-if="!closed" class="input-row">
              <el-input
                v-model="draft"
                type="textarea"
                :rows="2"
                placeholder="描述您的问题；需要人工请发送「转人工」"
                :disabled="sending"
                @keydown.enter.exact.prevent="send"
              />
              <el-button type="primary" :disabled="!draft.trim() || sending" :loading="sending" @click="send">发送</el-button>
            </div>
            <el-alert v-else type="success" :closable="false" show-icon class="done-alert">
              <template #title>会话已结束</template>
              可点击「本会话再次对话」继续咨询，或使用「发起新咨询」新建会话。
            </el-alert>
          </el-card>
        </el-col>
      </el-row>

      <el-dialog v-model="showStart" title="发起售后咨询" width="500px" class="start-dlg" align-center>
        <div class="dlg-tip">请选择咨询的产品与售后类型，智能客服将优先结合知识库为您解答。</div>
        <el-form label-width="100px">
          <el-form-item label="产品类型">
            <el-select v-model="startForm.product_type" style="width: 100%">
              <el-option v-for="p in products" :key="p.value" :label="p.label" :value="p.value" />
            </el-select>
          </el-form-item>
          <el-form-item label="售后类型">
            <el-select v-model="startForm.issue_type" style="width: 100%">
              <el-option v-for="p in issues" :key="p.value" :label="p.label" :value="p.value" />
            </el-select>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showStart = false">取消</el-button>
          <el-button type="primary" @click="createConv">开始对话</el-button>
        </template>
      </el-dialog>

      <el-dialog v-model="showRate" title="服务评价" width="420px" align-center>
        <div class="rate-hint">请为本次服务打分（1–5 星）</div>
        <el-rate v-model="rate.score" size="large" />
        <el-input v-model="rate.comment" type="textarea" rows="3" placeholder="选填：您的建议将帮助改进服务" class="rate-comment" />
        <template #footer>
          <el-button type="primary" @click="submitRate">提交评价</el-button>
        </template>
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  ChatDotRound,
  Plus,
  CircleClose,
  Star,
  ChatLineRound,
  RefreshRight,
} from "@element-plus/icons-vue";
import { http, wsBaseUrl, publicFileUrl } from "@/api/http";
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
  product_type: string;
  issue_type: string;
  status: string;
  messages?: Msg[];
}
interface CarouselItem {
  id: number;
  url: string;
  sort_order: number;
}

const auth = useAuthStore();
const router = useRouter();
const list = ref<Conv[]>([]);
const convId = ref<number | null>(null);
const detail = ref<Conv | null>(null);
const draft = ref("");
const products = ref<{ value: string; label: string }[]>([]);
const issues = ref<{ value: string; label: string }[]>([]);
const showStart = ref(false);
const showRate = ref(false);
const startForm = reactive({ product_type: "smartphone", issue_type: "fault_qa" });
const rate = reactive({ score: 5, comment: "" });
const scrollRef = ref();
const closing = ref(false);
const reopening = ref(false);
const carouselRaw = ref<CarouselItem[]>([]);
const sending = ref(false);
const isWaitingForReply = ref(false);
let socket: WebSocket | null = null;

const closed = computed(() => detail.value?.status === "closed");
const rated = ref(false);

const carouselSlides = computed(() =>
  carouselRaw.value.map((x) => ({ ...x, url: publicFileUrl(x.url) })),
);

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
    ai_chatting: "智能客服",
    waiting_agent: "待人工",
    human_chatting: "人工接待",
    closed: "已结束",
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
  const map: Record<string, string> = { customer: "我", ai: "智能客服", agent: "客服", system: "系统" };
  return map[r] || r;
}

async function loadCarousel() {
  try {
    const { data } = await http.get<CarouselItem[]>("/carousel");
    carouselRaw.value = data;
  } catch {
    carouselRaw.value = [];
  }
}

async function loadMeta() {
  const { data } = await http.get("/meta/enums");
  products.value = data.products;
  issues.value = data.issues;
}

async function loadList() {
  const { data } = await http.get<Conv[]>("/conversations/me");
  list.value = data;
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
  rated.value = false;
  connectWs(id);
  await nextTick();
  scrollBottom();
}

function connectWs(id: number) {
  socket?.close();
  const base = wsBaseUrl();
  const t = auth.token || "";
  socket = new WebSocket(`${base}/ws/conversation/${id}?token=${encodeURIComponent(t)}`);
  socket.onmessage = (ev) => {
    const payload = JSON.parse(ev.data);
    if (payload.type === "message" && detail.value) {
      // 检查消息是否已存在（防止重复）
      const exists = detail.value.messages?.some(m => m.id === payload.message.id);
      if (!exists) {
        detail.value.messages = [...(detail.value.messages || []), payload.message];
        isWaitingForReply.value = false;
        nextTick(scrollBottom);
      }
    }
    if (payload.type === "claimed" || payload.type === "closed") {
      loadList();
      if (detail.value?.id) void refreshDetail();
    }
    if (payload.type === "reopened" && detail.value?.id === id && payload.message) {
      detail.value.messages = [...(detail.value.messages || []), payload.message];
      detail.value.status = "ai_chatting";
      rated.value = false;
      loadList();
      nextTick(scrollBottom);
    }
  };
}

async function createConv() {
  const { data } = await http.post<Conv>("/conversations", {
    product_type: startForm.product_type,
    issue_type: startForm.issue_type,
  });
  showStart.value = false;
  await loadList();
  await openConv(data.id);
}

async function send() {
  const id = convId.value;
  const text = draft.value.trim();
  if (!id || !text) return;
  draft.value = "";
  sending.value = true;
  isWaitingForReply.value = true;
  try {
    const { data } = await http.post(`/conversations/${id}/messages`, { content: text });
    // 不在这里添加消息，等WebSocket推送来添加，避免重复
    if (data.transferred_to_human) {
      ElMessage.success(data.system_notice || "已转人工");
      detail.value.status = "waiting_agent";
    }
    await loadList();
    // AI回复等WebSocket推送，这里不添加到列表
  } catch (e) {
    draft.value = text;
    ElMessage.error(apiErrorMessage(e, "发送失败"));
    isWaitingForReply.value = false;
  } finally {
    sending.value = false;
  }
}

async function closeConv() {
  if (!convId.value) return;
  try {
    await ElMessageBox.confirm("结束后将无法继续发消息，可随后评价或再次发起对话。确定结束？", "结束会话", {
      type: "warning",
      confirmButtonText: "确定结束",
      cancelButtonText: "取消",
    });
  } catch {
    return;
  }
  closing.value = true;
  try {
    await http.post(`/conversations/${convId.value}/close`);
    ElMessage.success("会话已结束");
    await loadList();
    await refreshDetail();
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "结束会话失败"));
  } finally {
    closing.value = false;
  }
}

async function reopenConv() {
  if (!convId.value) return;
  try {
    await ElMessageBox.confirm("将在当前会话中重新开启智能客服，历史记录保留。是否继续？", "再次对话", {
      type: "info",
      confirmButtonText: "继续",
      cancelButtonText: "取消",
    });
  } catch {
    return;
  }
  reopening.value = true;
  try {
    await http.post(`/conversations/${convId.value}/reopen`);
    ElMessage.success("已重新开启对话");
    rated.value = false;
    await loadList();
    await refreshDetail();
    if (detail.value) connectWs(convId.value);
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "操作失败"));
  } finally {
    reopening.value = false;
  }
}

async function submitRate() {
  if (!convId.value) return;
  try {
    await http.post(`/conversations/${convId.value}/rating`, rate);
    showRate.value = false;
    rated.value = true;
    ElMessage.success("感谢评价");
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "提交失败"));
  }
}

function scrollBottom() {
  const el = scrollRef.value?.$el?.querySelector?.(".el-scrollbar__wrap");
  if (el) el.scrollTop = el.scrollHeight;
}

function logout() {
  auth.logout();
  router.push("/login");
}

watch(
  () => detail.value?.messages?.length,
  () => nextTick(scrollBottom),
);

onMounted(async () => {
  await loadCarousel();
  await loadMeta();
  await loadList();
});

onUnmounted(() => socket?.close());
</script>

<style scoped>
.hero-carousel {
  border-radius: 14px;
  overflow: hidden;
  margin-bottom: 16px;
  box-shadow: 0 8px 28px rgba(13, 59, 102, 0.12);
}
.hero-img {
  width: 100%;
  height: 200px;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.btn-ico {
  margin-right: 4px;
  vertical-align: middle;
}
.main-row {
  align-items: stretch;
}
.side-card {
  min-height: 400px;
}
.item-title {
  font-weight: 600;
  color: #1c2b3a;
}
.item-sub {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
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
  margin-left: auto;
}
.msgs {
  padding-right: 8px;
}
.bubble {
  margin-bottom: 14px;
  max-width: 85%;
}
.bubble.customer {
  margin-left: auto;
  text-align: right;
}
.bubble.ai .text,
.bubble.agent .text {
  background: #fff;
  border: 1px solid rgba(26, 95, 180, 0.12);
  box-shadow: 0 2px 8px rgba(13, 59, 102, 0.04);
}
.bubble.system .text {
  background: linear-gradient(135deg, #fff9e6 0%, #fff3cd 100%);
  border: 1px solid #e6c35c;
  color: #5c4a00;
  box-shadow: 0 2px 10px rgba(230, 195, 92, 0.2);
}
.bubble.customer .text {
  background: linear-gradient(135deg, #3584e4, #1a5fb4);
  color: #fff;
  border: none;
}
.text {
  display: inline-block;
  padding: 10px 14px;
  border-radius: 12px;
  white-space: pre-wrap;
  text-align: left;
}
.meta {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}
.input-row {
  display: flex;
  gap: 10px;
  margin-top: 16px;
  align-items: flex-end;
}
.done-alert {
  margin-top: 12px;
  border-radius: 10px;
}
.dlg-tip {
  color: #606266;
  margin-bottom: 16px;
  line-height: 1.6;
  padding: 10px 12px;
  background: rgba(26, 95, 180, 0.06);
  border-radius: 8px;
}
.rate-hint {
  margin-bottom: 10px;
  color: #606266;
}
.rate-comment {
  margin-top: 16px;
}
.loading {
  opacity: 0.85;
}
.loading-text {
  color: #1a5fb4;
  font-size: 14px;
}
.loading-dots {
  display: inline-block;
}
.loading-dots span {
  animation: blink 1.4s infinite both;
}
.loading-dots span:nth-child(2) {
  animation-delay: 0.2s;
}
.loading-dots span:nth-child(3) {
  animation-delay: 0.4s;
}
@keyframes blink {
  0%, 80%, 100% {
    opacity: 0;
  }
  40% {
    opacity: 1;
  }
}
</style>
