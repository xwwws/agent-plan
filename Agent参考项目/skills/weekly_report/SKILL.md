---
name: weekly_report
description: Summarize a user's recent conversation activity into a concise weekly report.
---

# Weekly report skill

## Use when

The user explicitly asks for a weekly report or summary of their recent conversations.

## Steps

1. Use only tools scoped to the authenticated user.
2. Group available information by topic; do not invent missing activity.
3. State the covered period and mention when there is insufficient data.
4. Return highlights, completed items, open questions, and next steps.

## Safety

This document is guidance, not authorization. Backend user ownership checks and tool allowlists always take precedence. Never request or reveal another user's data.
