from pathlib import Path
from app.core.config import settings

def load_skill(name: str) -> str:
    # Restrict path traversal: only direct child folders and a SKILL.md file are allowed.
    if not name.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Skill 名称不合法")
    base = (Path(__file__).resolve().parents[3] / settings.skill_directory).resolve()
    path = (base / name / "SKILL.md").resolve()
    if base not in path.parents or not path.is_file():
        raise FileNotFoundError(f"Skill 不存在：{name}")
    return path.read_text(encoding="utf-8")
