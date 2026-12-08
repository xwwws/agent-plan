from openai import OpenAI
from app.core.config import settings

def get_client() -> OpenAI:
    if not settings.llm_api_key or not settings.llm_base_url or not settings.llm_model:
        raise RuntimeError("请配置 LLM_BASE_URL、LLM_API_KEY 和 LLM_MODEL")
    return OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key,
                  timeout=settings.llm_timeout_seconds)

def answer_with_tools(messages: list[dict], user_id: str, max_rounds: int = 5) -> str:
    client = get_client()
    for _ in range(max_rounds):
        response = client.chat.completions.create(model=settings.llm_model, messages=messages,
                                                   tools=AGENT_TOOLS, tool_choice="auto")
        choice = response.choices[0]
        if not choice.message.tool_calls:
            return choice.message.content or ""
        messages.append(choice.message.model_dump(exclude_none=True))
        for call in choice.message.tool_calls:
            result = run_tool(call.function.name, call.function.arguments, user_id)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    raise RuntimeError("Agent 达到最大工具调用轮数")

def run_tool(name: str, arguments_json: str, user_id: str) -> str:
    import json
    from datetime import datetime, timezone
    args = json.loads(arguments_json or "{}")
    if name == "get_current_time":
        return datetime.now(timezone.utc).isoformat()
    if name == "count_my_conversations":
        from sqlalchemy import func, select
        from app.db.session import SessionLocal
        from app.models import Conversation
        db = SessionLocal()
        try:
            count = db.scalar(select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id))
            return str(count or 0)
        finally:
            db.close()
    raise ValueError(f"未注册的工具：{name}")

AGENT_TOOLS = [
    {"type": "function", "function": {
        "name": "get_current_time", "description": "获取当前 UTC 时间", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}}
    ,{"type": "function", "function": {
        "name": "count_my_conversations", "description": "统计当前登录用户自己的会话数量", "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}}
]
