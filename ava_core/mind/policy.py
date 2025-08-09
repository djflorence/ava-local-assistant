from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any


@dataclass
class BanterDirective:
    allow: bool
    max_intensity: int  # 0..3
    allowed_flavors: List[str]
    tokens_max: int
    sarcasm_allowed: bool


@dataclass
class NudgeDirective:
    allow: bool
    budget_remaining: int
    min_gap_minutes: int
    next_allowed_at: float  # epoch seconds


@dataclass
class ToastDirective:
    allow: bool
    respect_focus_assist: bool
    overlay_fallback: bool


@dataclass
class AdminDirective:
    allow: bool
    require_maker_checker: bool
    elevation_required: bool


@dataclass
class BudgetDirective:
    nli_enabled: bool
    selfcheck_enabled: bool
    fun_enabled: bool
    curiosity_enabled: bool


@dataclass
class PolicyBundle:
    banter: BanterDirective
    nudge: NudgeDirective
    toast: ToastDirective
    admin: AdminDirective
    budget: BudgetDirective
    affect: "AffectDirective"


@dataclass
class AffectDirective:
    P: float
    A: float
    D: float
    low_P: bool
    high_A: bool
    low_D: bool
    conf: float


def _get(ctx: Dict[str, Any], key: str, default: Any) -> Any:
    try:
        return ctx.get(key, default)
    except Exception:
        return default


def safe_context(ctx: Dict[str, Any]) -> PolicyBundle:
    """Produce typed directives from the current context.

    Expected ctx keys (optional):
      - flags: set[str] like {"clarifier","admin","risky","bad_news","high_contradiction"}
      - mood_P, mood_A: floats
      - rolling_p95_ms: float (latency)
      - fun_enabled, curiosity_enabled: bools (feature toggles)
    """
    flags = _get(ctx, "flags", set()) or set()
    mood_P = float(_get(ctx, "mood_P", 0.0) or 0.0)
    mood_A = float(_get(ctx, "mood_A", 0.0) or 0.0)
    p95 = float(_get(ctx, "rolling_p95_ms", 0.0) or 0.0)
    fun_toggle = bool(_get(ctx, "fun_enabled", True))
    curiosity_toggle = bool(_get(ctx, "curiosity_enabled", True))

    banter_allowed = not (flags & {"clarifier", "admin", "risky", "bad_news", "high_contradiction"})
    # Mood gate: keep jokes off when negative or rushed
    sarcasm_ok = banter_allowed and (mood_P >= -0.1) and (mood_A <= 0.6)
    # Budget degrade if p95 > 6000ms (P80 plan)
    degrade = p95 > 6000.0

    banter = BanterDirective(
        allow=banter_allowed and fun_toggle and (not degrade),
        max_intensity=1,
        allowed_flavors=["dry", "playful"] + (["sarcastic_mild"] if sarcasm_ok else []),
        tokens_max=24,
        sarcasm_allowed=sarcasm_ok,
    )

    nudge = NudgeDirective(
        allow=(mood_P >= -0.1) and (mood_A <= 0.6) and (not degrade) and curiosity_toggle,
        budget_remaining=int(_get(ctx, "nudge_budget_remaining", 8)),
        min_gap_minutes=int(_get(ctx, "nudge_min_gap_minutes", 30)),
        next_allowed_at=float(_get(ctx, "nudge_next_allowed_at", 0.0)),
    )

    toast = ToastDirective(
        allow=True,
        respect_focus_assist=bool(_get(ctx, "toast_respect_focus_assist", False)),
        overlay_fallback=True,
    )

    admin = AdminDirective(
        allow=True,
        require_maker_checker=bool("admin" in flags),
        elevation_required=bool(_get(ctx, "elevation_required", False)),
    )

    budget = BudgetDirective(
        nli_enabled=not degrade,
        selfcheck_enabled=True,
        fun_enabled=fun_toggle and (not degrade),
        curiosity_enabled=curiosity_toggle and (not degrade),
    )

    affect = AffectDirective(
        P=mood_P,
        A=mood_A,
        D=float(_get(ctx, "mood_D", 1.0) or 1.0),
        low_P=bool(mood_P < -0.1),
        high_A=bool(mood_A > 0.6),
        low_D=bool(float(_get(ctx, "mood_D", 1.0) or 1.0) < 0.2),
        conf=1.0,
    )
    return PolicyBundle(banter=banter, nudge=nudge, toast=toast, admin=admin, budget=budget, affect=affect)


