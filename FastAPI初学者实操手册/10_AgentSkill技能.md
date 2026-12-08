# 10 Agent Skill（技能）

## 做什么

建立一个可复用任务说明，例如周报整理 Skill；用户触发时加载步骤，再由 Agent 使用已有工具。

## 技术

Markdown/YAML Skill 描述、按需加载、工具注册表、用户确认和权限检查。

## 命令

```bash
mkdir -p app/agent_skills/weekly_report
touch app/agent_skills/weekly_report/SKILL.md
```

写清适用场景、步骤、允许工具、拒绝条件、输出格式。首版不需要 pip 新包；先由代码读取 Markdown，再喂给模型。Skill 不可替代后端安全校验。
