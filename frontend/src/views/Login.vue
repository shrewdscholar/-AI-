<template>
  <div class="cs-auth-bg">
    <el-card class="cs-auth-card" shadow="never">
      <div class="head-row">
        <div class="cs-brand-mark"><el-icon><Service /></el-icon></div>
        <div>
          <h1 class="cs-auth-title">售后智能服务中心</h1>
          <p class="cs-auth-sub">多轮对话 · 通义千问 · 人工无缝转接</p>
        </div>
      </div>
      <p class="hint">登录时请选择与账号一致的身份</p>
      <el-form :model="form" label-width="76px" size="large" @submit.prevent>
        <el-form-item label="身份">
          <el-radio-group v-model="form.role" class="role-group">
            <el-radio-button value="customer">客户</el-radio-button>
            <el-radio-button value="agent">客服</el-radio-button>
            <el-radio-button value="admin">管理员</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.username" autocomplete="username" placeholder="请输入用户名">
            <template #prefix><el-icon class="input-ico"><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            autocomplete="current-password"
            placeholder="请输入密码"
            @keyup.enter="onLogin"
          >
            <template #prefix><el-icon class="input-ico"><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" class="btn-main" :loading="loading" @click="onLogin">登 录</el-button>
          <el-button v-if="form.role === 'customer'" @click="$router.push('/register')">注册客户</el-button>
        </el-form-item>
      </el-form>
      <el-alert
        class="demo-alert"
        type="info"
        :closable="false"
        show-icon
      >
        <template #title>演示账号</template>
        客户 customer1 / customer123（电话 13800138001）· 客服 agent1 / agent123 · 管理员 admin / admin123
      </el-alert>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { User, Lock, Service } from "@element-plus/icons-vue";
import { http } from "@/api/http";
import { useAuthStore, type Role } from "@/stores/auth";
import { apiErrorMessage } from "@/utils/apiError";

const router = useRouter();
const auth = useAuthStore();
const loading = ref(false);
const form = reactive({
  username: "",
  password: "",
  role: "customer" as Role,
});

async function onLogin() {
  loading.value = true;
  try {
    const { data } = await http.post("/auth/login", {
      username: form.username,
      password: form.password,
      role: form.role,
    });
    console.log("登录成功:", data);
    auth.setSession(data.access_token, form.role, form.username);
    console.log("设置会话完成，准备跳转:", form.role);

    let targetRoute = "";
    if (form.role === "customer") targetRoute = "/customer";
    else if (form.role === "agent") targetRoute = "/agent";
    else targetRoute = "/admin";

    console.log("跳转到:", targetRoute);
   router.push(targetRoute);
  } catch (e: unknown) {
    console.error("登录失败:", e);
    ElMessage.error(apiErrorMessage(e, "登录失败"));
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.head-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 8px;
}
.hint {
  color: #5c6b7a;
  font-size: 0.88rem;
  margin: 0 0 18px;
}
.role-group {
  flex-wrap: wrap;
}
.input-ico {
  color: #909399;
}
.btn-main {
  min-width: 100px;
}
.demo-alert {
  margin-top: 8px;
  border-radius: 10px;
}
</style>
