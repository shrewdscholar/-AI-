<template>
  <div class="cs-app-bg">
    <div class="cs-shell">
      <header class="cs-topbar">
        <div class="cs-brand">
          <div class="cs-brand-mark"><el-icon><DataAnalysis /></el-icon></div>
          <div class="cs-brand-text">
            <strong>运营与数据管理</strong>
            <span>管理员 {{ auth.username }}</span>
          </div>
        </div>
        <el-button round @click="logout">退出登录</el-button>
      </header>

      <el-card class="cs-panel admin-tabs-card" shadow="never">
        <el-tabs v-model="tab" class="admin-tabs">
          <el-tab-pane label="数据看板" name="dash">
            <el-row :gutter="16" class="stat-row">
              <el-col :span="6" v-for="s in summaryCards" :key="s.t">
                <div class="stat-tile">
                  <div class="stat-num">{{ s.v }}</div>
                  <div class="stat-lbl">{{ s.t }}</div>
                  <div class="stat-deco" />
                </div>
              </el-col>
            </el-row>
            <el-row :gutter="16" class="chart-row">
              <el-col :span="12"><div ref="chartProduct" class="chart"></div></el-col>
              <el-col :span="12"><div ref="chartIssue" class="chart"></div></el-col>
            </el-row>
            <el-row :gutter="16" class="chart-row">
              <el-col :span="12"><div ref="chartDaily" class="chart"></div></el-col>
              <el-col :span="12"><div ref="chartResp" class="chart"></div></el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="用户管理" name="users">
            <el-table :data="users" stripe class="data-table" border>
              <el-table-column prop="id" label="ID" width="70" />
              <el-table-column prop="username" label="用户名" />
              <el-table-column prop="phone" label="联系电话" />
              <el-table-column prop="email" label="邮箱(选填)" show-overflow-tooltip />
              <el-table-column prop="role" label="角色" width="100" />
              <el-table-column prop="is_active" label="启用" width="80" />
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="会话记录" name="conv">
            <el-table :data="conversations" stripe class="data-table" border>
              <el-table-column prop="id" label="ID" width="70" />
              <el-table-column prop="customer_id" label="客户" width="80" />
              <el-table-column prop="agent_id" label="客服" width="80" />
              <el-table-column prop="product_type" label="产品" width="100" />
              <el-table-column prop="issue_type" label="类型" width="100" />
              <el-table-column prop="status" label="状态" width="110" />
              <el-table-column prop="summary" label="会话概览" show-overflow-tooltip min-width="120" />
              <el-table-column prop="message_count" label="消息" width="70" />
              <el-table-column label="操作" width="100" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" link @click="openConvDetail(row.id)">详情</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="首页轮播图" name="carousel">
            <p class="form-intro">用户端顶部轮播展示。支持 jpg/png/webp/gif，单张不超过 5MB。</p>
            <el-upload
              class="upload-block"
              :show-file-list="false"
              accept="image/*"
              :http-request="uploadCarousel"
            >
              <el-button type="primary">上传图片</el-button>
            </el-upload>
            <el-table :data="carouselList" stripe border class="data-table carousel-table">
              <el-table-column label="预览" width="120">
                <template #default="{ row }">
                  <el-image
                    :src="publicFileUrl(row.url)"
                    fit="cover"
                    class="thumb"
                    :preview-src-list="[publicFileUrl(row.url)]"
                  />
                </template>
              </el-table-column>
              <el-table-column prop="sort_order" label="排序" width="80" />
              <el-table-column prop="enabled" label="启用" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.enabled ? 'success' : 'info'">{{ row.enabled ? "是" : "否" }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="200">
                <template #default="{ row }">
                  <el-button type="warning" link @click="toggleCarousel(row.id)">切换显示</el-button>
                  <el-button type="danger" link @click="deleteCarousel(row.id)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="评价反馈" name="ratings">
            <el-table :data="ratings" stripe class="data-table" border>
              <el-table-column prop="id" label="ID" width="70" />
              <el-table-column prop="conversation_id" label="会话" />
              <el-table-column prop="score" label="评分" width="80" />
              <el-table-column prop="comment" label="评论" show-overflow-tooltip />
              <el-table-column prop="created_at" label="时间" width="180" />
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="创建客服" name="agent">
            <div class="agent-form-wrap">
              <p class="form-intro">新建账号默认角色为客服。邮箱、电话选填，但至少建议填写一项联系方式。</p>
              <el-form :model="agentForm" label-width="100px" class="agent-form">
                <el-form-item label="用户名"><el-input v-model="agentForm.username" /></el-form-item>
                <el-form-item label="联系电话"><el-input v-model="agentForm.phone" /></el-form-item>
                <el-form-item label="邮箱"><el-input v-model="agentForm.email" placeholder="选填" /></el-form-item>
                <el-form-item label="密码"><el-input v-model="agentForm.password" type="password" /></el-form-item>
                <el-form-item label="显示名"><el-input v-model="agentForm.agent_display_name" /></el-form-item>
                <el-form-item label="简介"><el-input v-model="agentForm.agent_bio" type="textarea" rows="3" /></el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="createAgent">创建客服账号</el-button>
                </el-form-item>
              </el-form>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-card>

      <el-dialog v-model="convDialogVisible" title="会话详情" width="640px" destroy-on-close @closed="convWorkspace = null">
        <template v-if="convWorkspace">
          <el-descriptions :column="1" border size="small" class="mb-16">
            <template #title>客户</template>
            <el-descriptions-item label="用户名">{{ convWorkspace.customer.username }}</el-descriptions-item>
            <el-descriptions-item label="姓名">{{ convWorkspace.customer.full_name || "—" }}</el-descriptions-item>
            <el-descriptions-item label="联系电话">{{ convWorkspace.customer.phone || "—" }}</el-descriptions-item>
          </el-descriptions>
          <el-descriptions :column="1" border size="small" class="mb-16">
            <template #title>客服</template>
            <el-descriptions-item label="接待人">
              {{
                convWorkspace.agent_user
                  ? convWorkspace.agent_user.agent_display_name || convWorkspace.agent_user.username
                  : "未接入"
              }}
            </el-descriptions-item>
            <el-descriptions-item v-if="convWorkspace.agent_user" label="电话">
              {{ convWorkspace.agent_user.phone || "—" }}
            </el-descriptions-item>
          </el-descriptions>
          <div class="summary-edit">
            <div class="fw-600 mb-8">会话概览（管理员可直接修改）</div>
            <el-input v-model="convSummaryDraft" type="textarea" :rows="5" />
            <el-button type="primary" class="mt-12" @click="saveConvSummary">保存概览</el-button>
          </div>
        </template>
        <div v-else-if="convDialogVisible" v-loading="convLoading" class="dlg-loading" />
      </el-dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import type { UploadRequestOptions } from "element-plus";
import * as echarts from "echarts";
import { ElMessage, ElMessageBox } from "element-plus";
import { DataAnalysis } from "@element-plus/icons-vue";
import { http, publicFileUrl } from "@/api/http";
import { useAuthStore } from "@/stores/auth";
import { apiErrorMessage } from "@/utils/apiError";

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
}

const auth = useAuthStore();
const router = useRouter();
const tab = ref("dash");
const dash = ref<any>({});
const resp = ref<any>({});
const users = ref<any[]>([]);
const conversations = ref<any[]>([]);
const ratings = ref<any[]>([]);
const carouselList = ref<{ id: number; url: string; sort_order: number; enabled: boolean }[]>([]);
const chartProduct = ref<HTMLDivElement>();
const chartIssue = ref<HTMLDivElement>();
const chartDaily = ref<HTMLDivElement>();
const chartResp = ref<HTMLDivElement>();

const convDialogVisible = ref(false);
const convLoading = ref(false);
const convWorkspace = ref<Workspace | null>(null);
const convSummaryDraft = ref("");
const activeConvId = ref<number | null>(null);

const agentForm = ref({
  username: "",
  email: "",
  phone: "",
  password: "",
  agent_display_name: "",
  agent_bio: "",
});

const summaryCards = computed(() => {
  const s = dash.value.summary || {};
  return [
    { t: "注册客户", v: s.customers ?? "—" },
    { t: "客服账号", v: s.agents ?? "—" },
    { t: "会话总数", v: s.conversations ?? "—" },
    { t: "平均评分", v: s.avg_rating ?? "—" },
  ];
});

async function loadDash() {
  const [{ data: d }, { data: r }] = await Promise.all([
    http.get("/analytics/dashboard"),
    http.get("/analytics/response-stats"),
  ]);
  dash.value = d;
  resp.value = r;
}

async function loadUsers() {
  const { data } = await http.get("/admin/users?limit=200");
  users.value = data;
}

async function loadConv() {
  const { data } = await http.get("/admin/conversations?limit=200");
  conversations.value = data;
}

async function loadRatings() {
  const { data } = await http.get("/admin/ratings?limit=200");
  ratings.value = data;
}

async function loadCarousel() {
  const { data } = await http.get("/admin/carousel");
  carouselList.value = data;
}

async function uploadCarousel(options: UploadRequestOptions) {
  const fd = new FormData();
  fd.append("file", options.file as File);
  try {
    await http.post("/admin/carousel/upload", fd);
    ElMessage.success("上传成功");
    loadCarousel();
    options.onSuccess?.({} as any);
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "上传失败"));
    options.onError?.(e as any);
  }
}

async function deleteCarousel(id: number) {
  try {
    await ElMessageBox.confirm("确定删除该图片？文件将一并删除。", "删除", { type: "warning" });
    await http.delete(`/admin/carousel/${id}`);
    ElMessage.success("已删除");
    loadCarousel();
  } catch {
    /* cancel */
  }
}

async function toggleCarousel(id: number) {
  try {
    await http.patch(`/admin/carousel/${id}/toggle`);
    loadCarousel();
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "操作失败"));
  }
}

async function openConvDetail(id: number) {
  activeConvId.value = id;
  convDialogVisible.value = true;
  convWorkspace.value = null;
  convLoading.value = true;
  try {
    const { data } = await http.get<Workspace>(`/conversations/${id}/workspace`);
    convWorkspace.value = data;
    convSummaryDraft.value = data.summary || "";
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "加载失败"));
    convDialogVisible.value = false;
  } finally {
    convLoading.value = false;
  }
}

async function saveConvSummary() {
  if (!activeConvId.value) return;
  try {
    const { data } = await http.patch<Workspace>(`/conversations/${activeConvId.value}/summary`, {
      summary: convSummaryDraft.value,
    });
    convWorkspace.value = data;
    ElMessage.success("已保存");
    loadConv();
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "保存失败"));
  }
}

function renderCharts() {
  if (!chartProduct.value) return;
  const pie = (el: HTMLElement, title: string, seriesData: { name: string; value: number }[]) => {
    const ch = echarts.init(el);
    ch.setOption({
      title: { text: title, left: "center", textStyle: { fontSize: 14 } },
      tooltip: { trigger: "item" },
      color: ["#3584e4", "#62a0ea", "#87ceeb", "#26a269", "#e5a50a"],
      series: [{ type: "pie", radius: ["38%", "65%"], data: seriesData, label: { formatter: "{b}\n{d}%" } }],
    });
  };
  pie(chartProduct.value, "产品分布", dash.value.product_distribution || []);
  if (chartIssue.value) {
    pie(chartIssue.value, "问题类型分布", dash.value.issue_distribution || []);
  }
  if (chartDaily.value) {
    const ch = echarts.init(chartDaily.value);
    const rows = dash.value.conversations_per_day || [];
    ch.setOption({
      title: { text: "近14日咨询量", left: "center", textStyle: { fontSize: 14 } },
      grid: { left: 48, right: 24, bottom: 40, top: 48 },
      xAxis: { type: "category", data: rows.map((x: any) => x.date), axisLabel: { rotate: 30 } },
      yAxis: { type: "value" },
      series: [{ type: "bar", data: rows.map((x: any) => x.count), itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: "#62a0ea" }, { offset: 1, color: "#3584e4" }]) } }],
    });
  }
  if (chartResp.value) {
    const ch = echarts.init(chartResp.value);
    const rows = resp.value.first_response_buckets || [];
    ch.setOption({
      title: {
        text: "人工首次响应分布",
        subtext: `样本 ${resp.value.sample_size || 0}`,
        left: "center",
        textStyle: { fontSize: 14 },
      },
      grid: { left: 48, right: 24, bottom: 40, top: 56 },
      xAxis: { type: "category", data: rows.map((x: any) => x.name) },
      yAxis: { type: "value" },
      series: [{ type: "bar", data: rows.map((x: any) => x.value), itemStyle: { color: "#26a269" } }],
    });
  }
}

async function createAgent() {
  try {
    const p: Record<string, unknown> = {
      username: agentForm.value.username,
      password: agentForm.value.password,
      agent_display_name: agentForm.value.agent_display_name || undefined,
      agent_bio: agentForm.value.agent_bio || undefined,
    };
    if (agentForm.value.email?.trim()) p.email = agentForm.value.email.trim();
    if (agentForm.value.phone?.trim()) p.phone = agentForm.value.phone.trim();
    await http.post("/admin/agents", p);
    ElMessage.success("已创建客服账号");
    agentForm.value = { username: "", email: "", phone: "", password: "", agent_display_name: "", agent_bio: "" };
    loadUsers();
  } catch (e) {
    ElMessage.error(apiErrorMessage(e, "创建失败"));
  }
}

function logout() {
  auth.logout();
  router.push("/login");
}

watch(tab, (v) => {
  if (v === "users") loadUsers();
  if (v === "conv") loadConv();
  if (v === "ratings") loadRatings();
  if (v === "carousel") loadCarousel();
  if (v === "dash") setTimeout(renderCharts, 100);
});

onMounted(async () => {
  await loadDash();
  await loadUsers();
  await loadConv();
  await loadRatings();
  setTimeout(renderCharts, 0);
});
</script>

<style scoped>
.admin-tabs-card :deep(.el-card__body) {
  padding: 8px 16px 20px;
}
.admin-tabs :deep(.el-tabs__header) {
  margin-bottom: 18px;
}
.admin-tabs :deep(.el-tabs__item) {
  font-weight: 500;
}
.stat-row {
  margin-bottom: 8px;
}
.stat-tile {
  position: relative;
  overflow: hidden;
  border-radius: 12px;
  padding: 20px 18px;
  background: linear-gradient(135deg, #fff 0%, #f0f6ff 100%);
  border: 1px solid rgba(26, 95, 180, 0.12);
  box-shadow: 0 4px 16px rgba(13, 59, 102, 0.06);
}
.stat-num {
  font-size: 28px;
  font-weight: 700;
  background: linear-gradient(90deg, #1a5fb4, #62a0ea);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.stat-lbl {
  color: #606266;
  margin-top: 6px;
  font-size: 0.9rem;
}
.stat-deco {
  position: absolute;
  right: -20px;
  bottom: -20px;
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: rgba(53, 132, 228, 0.08);
}
.chart-row {
  margin-top: 12px;
}
.chart {
  height: 300px;
  background: linear-gradient(180deg, #fff, #fafbfd);
  border-radius: 12px;
  padding: 8px;
  border: 1px solid rgba(26, 95, 180, 0.08);
}
.data-table {
  border-radius: 8px;
}
.upload-block {
  margin-bottom: 16px;
}
.thumb {
  width: 96px;
  height: 56px;
  border-radius: 6px;
}
.carousel-table {
  margin-top: 8px;
}
.agent-form-wrap {
  max-width: 560px;
  padding: 8px 0 16px;
}
.form-intro {
  color: #606266;
  margin: 0 0 16px;
  line-height: 1.6;
  padding: 12px 14px;
  background: rgba(26, 95, 180, 0.06);
  border-radius: 10px;
  border-left: 4px solid #3584e4;
}
.agent-form :deep(.el-input),
.agent-form :deep(.el-textarea) {
  max-width: 400px;
}
.mb-16 {
  margin-bottom: 16px;
}
.mb-8 {
  margin-bottom: 8px;
}
.mt-12 {
  margin-top: 12px;
}
.fw-600 {
  font-weight: 600;
}
.dlg-loading {
  min-height: 120px;
}
.summary-edit {
  margin-top: 8px;
}
</style>
