from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from app.api.deps import DbDep, CurrentUser
from app.models import AgentTask
from app.schemas import TaskCreate, TaskOut
from app.services.queue import publish_task

router = APIRouter(prefix="/agent/tasks", tags=["agent-tasks"])

@router.post("", response_model=TaskOut, status_code=202)
def create_task(data: TaskCreate, db: DbDep, user: CurrentUser):
    task = AgentTask(user_id=user.id, payload={"prompt": data.prompt}, status="pending")
    db.add(task); db.commit(); db.refresh(task)
    try:
        publish_task(task.id)
    except Exception:
        task.status = "queue_error"
        task.error = "消息队列暂不可用；任务记录已保留，可由管理员重试"
        db.commit()
        raise HTTPException(status_code=503, detail="消息队列暂不可用；任务记录已保留")
    return task

@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: DbDep, user: CurrentUser):
    task = db.scalar(select(AgentTask).where(AgentTask.id == task_id, AgentTask.user_id == user.id))
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task
