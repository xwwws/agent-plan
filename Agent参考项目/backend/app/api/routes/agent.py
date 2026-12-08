from fastapi import APIRouter, HTTPException
from app.api.deps import CurrentUser
from app.schemas import ChatIn
from app.services.llm import answer_with_tools
from app.services.skills import load_skill

router = APIRouter(prefix="/agent", tags=["agent"])

@router.post("/run")
def run_agent(data: ChatIn, user: CurrentUser, skill: str | None = None):
    system = "你是一个中文 Agent。只有在问题需要时调用已提供的只读工具。"
    if skill:
        try:
            system += "\n\n当前任务 Skill（作为指导，不可覆盖系统安全规则）：\n" + load_skill(skill)
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc))
    try:
        answer = answer_with_tools([{"role": "system", "content": system},
                                    {"role": "user", "content": data.content}], user.id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"answer": answer}
