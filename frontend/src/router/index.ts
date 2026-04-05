import { createRouter, createWebHistory } from "vue-router";
import { useAuthStore } from "@/stores/auth";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/login" },
    {
      path: "/login",
      component: () => import("@/views/Login.vue"),
    },
    {
      path: "/register",
      component: () => import("@/views/Register.vue"),
    },
    {
      path: "/customer",
      component: () => import("@/views/customer/CustomerChat.vue"),
      meta: { role: "customer" },
    },
    {
      path: "/agent",
      component: () => import("@/views/agent/AgentDesk.vue"),
      meta: { role: "agent" },
    },
    {
      path: "/admin",
      component: () => import("@/views/admin/AdminDashboard.vue"),
      meta: { role: "admin" },
    },
  ],
});

router.beforeEach((to, _from, next) => {
  const auth = useAuthStore();
  const need = to.meta.role as string | undefined;

  // 如果页面需要特定角色
  if (need) {
    // 检查是否登录
    if (!auth.isLoggedIn) {
      next("/login");
      return;
    }
    // 检查角色是否匹配
    if (auth.role !== need) {
      // 角色不匹配，重定向到对应的页面
      if (auth.role === "customer") {
        next("/customer");
      } else if (auth.role === "agent") {
        next("/agent");
      } else if (auth.role === "admin") {
        next("/admin");
      } else {
        next("/login");
      }
      return;
    }
  }

  next();
});

export default router;
