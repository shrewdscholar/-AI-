/** 解析 FastAPI 常见错误结构 */
export function apiErrorMessage(err: unknown, fallback = "请求失败"): string {
  const d = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    return d.map((x: { msg?: string }) => x?.msg).filter(Boolean).join("；") || fallback;
  }
  return fallback;
}
