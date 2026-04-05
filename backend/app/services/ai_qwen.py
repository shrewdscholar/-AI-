from typing import Any

from app.config import settings


def build_system_prompt(product_type: str, issue_type: str, kb_snippets: list[str]) -> str:
    kb = "\n\n".join(kb_snippets) if kb_snippets else "（当前知识库无直接匹配条目，请根据通用售后常识谨慎回答。）"
    return f"""你是电子产品售后智能客服。当前用户咨询：
- 产品类别代码: {product_type}
- 售后类型代码: {issue_type}

请优先依据以下「知识库摘录」回答；若知识库不足以解决问题，可结合常识给出清晰、安全的建议。涉及保修时请提醒用户提供购买凭证与购买时间；维修与寄修可引导用户记录官方电话与地址。
回答简洁专业，使用中文。

【知识库摘录】
{kb}
"""


def call_qwen(messages: list[dict[str, str]], system: str) -> str:
    if not settings.dashscope_api_key:
        return (
            "【演示模式】未配置 DASHSCOPE_API_KEY，无法调用通义千问。"
            "请在 backend/.env 中设置后重启服务。以下为占位回复："
            "建议您描述具体故障现象或提供订单信息，如需人工请回复「转人工」。"
        )
    try:
        import dashscope
        from dashscope import Generation

        dashscope.api_key = settings.dashscope_api_key
        rsp = Generation.call(
            settings.qwen_model,
            messages=[{"role": "system", "content": system}]
            + [{"role": m["role"], "content": m["content"]} for m in messages],
            result_format="message",
        )
        if rsp.status_code != 200:
            return f"智能服务暂时不可用（{getattr(rsp, 'code', '')}），请稍后再试或输入「转人工」。"
        output: Any = rsp.output
        if output and getattr(output, "choices", None):
            return output.choices[0].message.content or ""
        if isinstance(output, dict) and output.get("choices"):
            return output["choices"][0]["message"]["content"] or ""
        return str(output)
    except Exception as exc:  # noqa: BLE001
        return f"智能服务异常：{exc}。请稍后重试或输入「转人工」。"
