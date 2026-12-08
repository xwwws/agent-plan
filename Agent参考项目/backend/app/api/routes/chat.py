import json
from uuid import uuid4
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from app.api.deps import DbDep, CurrentUser
from app.db.session import SessionLocal
from app.models import Conversation, Message
from app.schemas import ChatIn
from app.services.redis_lock import acquire_conversation_lock, release_conversation_lock
from app.services.llm import get_client
from app.core.config import settings

router = APIRouter(tags=["chat"])

@router.post("/conversations/{conversation_id}/chat/stream")
def stream_chat(conversation_id: str, data: ChatIn, db: DbDep, user: CurrentUser):
    conversation = db.scalar(select(Conversation).where(Conversation.id == conversation_id,
                                                        Conversation.user_id == user.id))
    if not conversation:
        raise HTTPException(status_code=404, detail="会话不存在")
    try:
        lock_token = acquire_conversation_lock(conversation_id)
    except Exception:
        raise HTTPException(status_code=503, detail="Redis 暂不可用")
    if not lock_token:
        raise HTTPException(status_code=409, detail="该会话已有生成任务")
    user_message = Message(conversation_id=conversation_id, role="user", content=data.content)
    db.add(user_message); db.commit()
    user_id = user.id

    def generate():
        answer_parts: list[str] = []
        session = SessionLocal()
        try:
            history = list(session.scalars(select(Message).where(Message.conversation_id == conversation_id)
                                           .order_by(Message.created_at.asc()).limit(100)))
            messages = [{"role": "system", "content": "你是一个有帮助的中文 AI 助手。"}]
            messages.extend({"role": item.role, "content": item.content} for item in history
                            if item.role in {"user", "assistant"})
            if not settings.llm_api_key or not settings.llm_base_url or not settings.llm_model:
                yield "data: " + json.dumps({"type": "error", "message": "请先配置 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL"}, ensure_ascii=False) + "\n\n"
                return
            stream = get_client().chat.completions.create(model=settings.llm_model, messages=messages,
                                                          stream=True, temperature=0.4)
            for chunk in stream:
                text = chunk.choices[0].delta.content or ""
                if text:
                    answer_parts.append(text)
                    yield "data: " + json.dumps({"type": "delta", "content": text}, ensure_ascii=False) + "\n\n"
            answer = "".join(answer_parts)
            if answer:
                session.add(Message(conversation_id=conversation_id, role="assistant", content=answer,
                                    metadata_json={"model": settings.llm_model}))
                session.commit()
                yield "data: " + json.dumps({"type": "done"}) + "\n\n"
        except Exception as exc:
            session.rollback()
            # Do not send provider credentials or full internal traceback to the client.
            yield "data: " + json.dumps({"type": "error", "message": "模型请求失败，请检查服务端日志"}, ensure_ascii=False) + "\n\n"
        finally:
            session.close()
            release_conversation_lock(conversation_id, lock_token)

    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
