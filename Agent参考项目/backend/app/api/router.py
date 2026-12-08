from fastapi import APIRouter
from app.api.routes import auth, conversations, chat, tasks, knowledge, agent

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(conversations.router)
api_router.include_router(chat.router)
api_router.include_router(tasks.router)
api_router.include_router(knowledge.router)
api_router.include_router(agent.router)
