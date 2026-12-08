"""Optional comparison implementation; the default API path uses the plain Python loop."""
from app.core.config import settings

def run_with_langchain(prompt: str, user_id: str) -> str:
    try:
        from langchain.agents import create_agent
        from langchain.tools import tool
        from langchain_openai import ChatOpenAI
    except ImportError as exc:
        raise RuntimeError("Install requirements-agent-frameworks.txt to try LangChain") from exc

    @tool
    def count_my_conversations() -> int:
        """Count conversations belonging to the authenticated user."""
        from sqlalchemy import func, select
        from app.db.session import SessionLocal
        from app.models import Conversation
        db = SessionLocal()
        try:
            return int(db.scalar(select(func.count()).select_from(Conversation)
                                 .where(Conversation.user_id == user_id)) or 0)
        finally:
            db.close()

    model = ChatOpenAI(model=settings.llm_model, base_url=settings.llm_base_url,
                       api_key=settings.llm_api_key, timeout=settings.llm_timeout_seconds)
    agent = create_agent(model=model, tools=[count_my_conversations],
                         system_prompt="你是中文 Agent。只能通过工具查询当前用户自己的会话数据。")
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
    return str(result["messages"][-1].content)
