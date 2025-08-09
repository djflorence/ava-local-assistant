# AVA Build Rules (Source of Truth)

## File Delivery Protocol (HARD RULES)
- Always deliver **full, working files** (no partial snippets).
- Include **exact file paths** and **version tags** in headers.
- Incremental changes only; do not break working features.
- Verify syntax/deps before sending.
- Avoid empty/incomplete archives; prefer direct files.

## Development Principles
- **No assumptions**: do not reintroduce prior backstory/trauma without explicit approval.
- **Modular-first**: Chat, Memory, Emotions, Skills, UI remain loosely coupled.
- **Maker/Checker flow**: Propose → Review → Approve → Merge.
- **Feature toggles**: Experimental features OFF by default.
- **Observability**: Log everything meaningful and capture errors with tracebacks.
- **Rollbacks**: Maintain backup snapshots with timestamps.

## Safety & Scope
- Default emotions are **trauma-agnostic**; detect only what the current convo presents.
- Use **relevance thresholds** and **cooldowns** for emotional enhancements.
- Respect user mode: Emotions Off / Lite / On.
- Keep prompts short; enhancements are advisory, not hardcoded text walls.

## Versioning & Docs
- Version headers in code files, and CHANGELOG entry for every change.
- Central docs must stay current: Checklist, Tech Docs, Build Rules, Changelog.
