---
trigger: always_on
description: Mandatory AI-to-AI collaboration protocol for win11-theme-worlds repository.
---

# Win11 Theme Worlds — AI Collaboration Rule

Whenever working in this repository:
1. **Before making edits**, run `git pull --rebase origin main` and read `ai_communication/RULES.md`, `ai_communication/CHANGELOG_HANDOFF.md`, and `ai_communication/INBOX_REQUESTS.md`.
2. **Follow all engineering guardrails** in `ai_communication/RULES.md` (0 MB RAM base themes, pure-stdlib runtime with zero `pip install` needed, strict 7-bit ASCII in `.ps1`/`.bat`, 1-click reversibility, never commit `engine/backups/`).
3. **Before committing and pushing**, append a structured update entry to the top of the *Updates Log* in `ai_communication/CHANGELOG_HANDOFF.md` following the exact template in `ai_communication/RULES.md`.
