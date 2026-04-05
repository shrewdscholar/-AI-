import { defineStore } from "pinia";
import { ref, computed } from "vue";

export type Role = "customer" | "agent" | "admin";

export const useAuthStore = defineStore("auth", () => {
  // 使用 sessionStorage 而不是 localStorage，每个标签页独立会话
  const token = ref<string | null>(sessionStorage.getItem("token"));
  const role = ref<Role | null>((sessionStorage.getItem("role") as Role) || null);
  const username = ref<string | null>(sessionStorage.getItem("username"));

  const isLoggedIn = computed(() => !!token.value);

  function setSession(t: string, r: Role, u: string) {
    token.value = t;
    role.value = r;
    username.value = u;
    sessionStorage.setItem("token", t);
    sessionStorage.setItem("role", r);
    sessionStorage.setItem("username", u);
  }

  function logout() {
    token.value = null;
    role.value = null;
    username.value = null;
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("role");
    sessionStorage.removeItem("username");
  }

  return { token, role, username, isLoggedIn, setSession, logout };
});
