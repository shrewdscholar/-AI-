<template>
  <div class="cs-auth-bg">
    <el-card class="cs-auth-card" shadow="never">
      <div class="head-row">
        <div class="cs-brand-mark"><el-icon><EditPen /></el-icon></div>
        <div>
          <h1 class="cs-auth-title">客户注册</h1>
          <p class="cs-auth-sub">使用联系电话注册，享受智能售后与人工支持</p>
        </div>
      </div>
      <el-form :model="form" label-width="88px" size="large">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="3–64 个字符">
            <template #prefix><el-icon class="input-ico"><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.phone" placeholder="手机号或座机，至少 8 位">
            <template #prefix><el-icon class="input-ico"><Phone /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位">
            <template #prefix><el-icon class="input-ico"><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.full_name" placeholder="选填">
            <template #prefix><el-icon class="input-ico"><Avatar /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="选填">
            <template #prefix><el-icon class="input-ico"><Message /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" class="btn-main" :loading="loading" @click="submit">创建账号</el-button>
          <el-button @click="$router.push('/login')">返回登录</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { User, Lock, Message, Avatar, EditPen, Phone } from "@element-plus/icons-vue";
import { http } from "@/api/http";
import { apiErrorMessage } from "@/utils/apiError";

const router = useRouter();
const loading = ref(false);
const form = reactive({
  username: "",
  phone: "",
  password: "",
  full_name: "",
  email: "" as string | undefined,
  role: "customer",
});

async function submit() {
  loading.value = true;
  try {
    const payload: Record<string, unknown> = {
      username: form.username,
      phone: form.phone,
      password: form.password,
      full_name: form.full_name || undefined,
      role: "customer",
    };
    if (form.email?.trim()) payload.email = form.email.trim();
    await http.post("/auth/register", payload);
    ElMessage.success("注册成功，请登录");
    router.push("/login");
  } catch (e: unknown) {
    ElMessage.error(apiErrorMessage(e, "注册失败"));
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
  margin-bottom: 20px;
}
.input-ico {
  color: #909399;
}
.btn-main {
  min-width: 100px;
}
</style>
