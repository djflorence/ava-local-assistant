
# AVA Story Onboarding — One‑Pager Checklist (Cinematic)
**As of:** 2025-08-08 23:19:17

## A) Pre‑flight (5–10 min)
1. **Freeze background writers**
   - `CURIOSITY_ENABLE=false`
   - `NEWS_AUTOPROMOTE=false`
2. **Privacy defaults**
   - `STORY_PRIVATE_MODE=true`
   - `STORY_VAULT_ENCRYPTION=true|false` (DPAPI at rest if `true`)
3. **Story SLO (cinematic)**
   - `STORY_SLO_P80_MS=8500`
   - `STORY_SLO_P95_MS=11000`
   - `STORY_HARD_CAP_MS=12000`
   - `STORY_FIRST_BYTE_DEADLINE_MS=1200`
   - `STORY_PROGRESSIVE_SEND_ENABLE=true`
   - `STORY_PREFETCH_NEXT_BEAT=true`
4. **Pin behavior keys** (used immediately after):  
   `tone.brevity, tone.formality, fun.sarcasm_allowed, curiosity.tastes, maker_checker.strictness, voice.tldr_enabled, work.apps.priority.*, dnd.hours`
5. **Snapshot current persona** (for easy rollback)
   - Export to: `runtime/state/persona_snapshot_before.json` (use the template below).

## B) Health checks (2–3 min)
- Chips renderer status = **ok**
- `FINALIZER_STORY_ENABLE=true` and `ONBOARDING_ENABLE=true`
- Gating verified: not in `admin|risky|clarifier|bad_news`, mood gate (P ≥ −0.1, A ≤ 0.6)

## C) Run the episode (8 beats, private)
- Each beat shows **Consent strip**: *Add to Vault / Add to General / Just this chat / Skip* (+ **Undo** for 30s).
- **One write per beat** (debounced). Store **evidence** = chip label or **redacted** line from free‑text.
- If mood drops or flags appear → **Pause** (offer Resume toast later).

## D) Post‑flight (immediate)
1. **Refresh identity block** (60–90 tokens) from learned prefs.
2. **Apply Style Fingerprint** (brevity/formality/emoji/snark/examples/avg sentence) on the **next normal turn**.
3. **Curiosity retune** to your tastes; re‑enable curiosity at **2–3/day** for 48h, then up to your cap.
4. **Maker–Checker strictness** set from your risk choice.
5. **App drivers** ranked from your loadout (chips & suggestions prefer these).
6. **Voice TL;DR** toggled per your preference (`voice.tldr_enabled`, `voice.max_seconds`).

## E) Re‑enable background writers
- Flip back when ready:  
  `CURIOSITY_ENABLE=true` (start limited), `NEWS_AUTOPROMOTE=true` (optional)

## F) Acceptance (quick pass/fail)
- ≥ **6/8 beats** in ≤ **10 min**
- ≥ **10 memory updates**, ≥ **4 pinned**, each **confidence ≥ 0.7**
- Story SLO: **P80 ≤ 8.5s**, **P95 ≤ 11.0s**, **first byte ≤ 1.2s**
- Next normal turn reflects **new style** (brevity/accents)
- Privacy honored: vault items local‑only; **no content** in telemetry

## G) Rollback (if needed)
- Restore `runtime/state/persona_snapshot_before.json` → apply via your existing persona loader.
- Keep `NEWS_AUTOPROMOTE=false` and `CURIOSITY_ENABLE=false` until stable.
