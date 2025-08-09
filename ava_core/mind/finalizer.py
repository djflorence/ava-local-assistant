from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any


STATE_DIR = Path("runtime/state"); STATE_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR = Path("runtime/logs"); LOGS_DIR.mkdir(parents=True, exist_ok=True)
POLICY_PATH = STATE_DIR / "finalizer_policy.yaml"
TRACE_LOG = LOGS_DIR / "finalizer_trace.jsonl"

try:
    import yaml  # type: ignore
except Exception:
    yaml = None  # type: ignore


@dataclass
class FinalizerChoice:
    id: str
    reason: str


def _append_trace(row: Dict[str, Any]) -> None:
    try:
        with TRACE_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def load_policy() -> Dict[str, Any]:
    if not POLICY_PATH.exists():
        # richer default aligned with spec
        text = (
            "version: 1\n"
            "priority_order: [CLARIFIER, PLAN_MAKER_CHECKER, NEWS_BRIEF, ACTION_CHIPS, EXEC_ANSWER, PROGRESSIVE]\n"
            "rules:\n"
            "  - id: need_clarifier\n"
            "    if: ['ctx.flags.clarifier == true']\n"
            "    choose: CLARIFIER\n"
            "\n"
            "  - id: safe_plan\n"
            "    if_all:\n"
            "      - 'ctx.risk <= 0.35'\n"
            "      - 'policy.admin.require_maker_checker == true'\n"
            "      - 'ui.health.maker_checker == ok'\n"
            "      - 'runner.preview.ready == true'\n"
            "      - 'policy.budget.selfcheck_enabled == true'\n"
            "    choose: PLAN_MAKER_CHECKER\n"
            "    else_if:\n"
            "      - id: small_plan_when_selfcheck_off\n"
            "        if_all:\n"
            "          - 'policy.budget.selfcheck_enabled == false'\n"
            "          - 'runner.preview.ready == true'\n"
            "          - 'runner.preview.blast_radius == low'\n"
            "          - 'runner.preview.elevation_required == false'\n"
            "        choose: PLAN_MAKER_CHECKER\n"
            "\n"
            "  - id: news_brief_safe\n"
            "    if_all:\n"
            "      - 'memory.has_news == true'\n"
            "      - 'ui.health.news_brief == ok'\n"
            "      - 'policy.budget.nli_enabled == true'\n"
            "      - "
            "        'memory.news_topics != [\'us_politics\'] or memory.politics_two_sources == true'\n"
            "    choose: NEWS_BRIEF\n"
            "\n"
            "  - id: story_beat\n"
            "    if_all:\n"
            "      - 'env.FINALIZER_STORY_ENABLE == true'\n"
            "      - 'ui.health.chips == ok'\n"
            "    choose: STORY_BEAT\n"
            "\n"
            "  - id: action_chips_when_app_known\n"
            "    if_all:\n"
            "      - 'ui.health.chips == ok'\n"
            "      - 'ctx.app.known == true'\n"
            "    choose: ACTION_CHIPS\n"
            "\n"
            "  - id: progressive_if_late\n"
            "    if_all:\n"
            "      - 'ctx.eta_ms > 7500'\n"
            "      - 'env.PROGRESSIVE_SEND_ENABLE == true'\n"
            "    choose: PROGRESSIVE\n"
            "\n"
            "  - id: default_exec\n"
            "    choose: EXEC_ANSWER\n"
        )
        try:
            POLICY_PATH.write_text(text, encoding="utf-8")
        except Exception:
            pass
    try:
        if yaml is not None:
            return yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8")) or {}
    except Exception:
        pass
    return {}


def _get_path(root: Dict[str, Any], path: str) -> Any:
    cur: Any = root
    for part in path.split('.'):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _eval_expr(expr: str, scope: Dict[str, Any]) -> bool:
    # supports equality/inequality, numeric compare, membership, truthy checks
    expr = expr.strip()
    if " in " in expr:
        left, right = [x.strip() for x in expr.split(" in ", 1)]
        val = _get_path(scope, left)
        right = right.strip().strip("[]").replace("'", "").replace('"', "")
        arr = [x.strip() for x in right.split(',') if x.strip()]
        return str(val) in arr
    for op in ("==", "!=", ">", "<"):
        if op in expr:
            left, right = [x.strip() for x in expr.split(op, 1)]
            val = _get_path(scope, left)
            if right.lower() in ("true", "false"):
                want = (right.lower() == "true")
                return (bool(val) is want) if op == "==" else (bool(val) is not want)
            if op in ("==", "!="):
                right_s = right.strip("'\"")
                return (str(val) == right_s) if op == "==" else (str(val) != right_s)
            try:
                v = float(val)
                r = float(right)
                return (v > r) if op == ">" else (v < r)
            except Exception:
                return False
    # truthy check of a dotted path
    val = _get_path(scope, expr)
    return bool(val)


def evaluate_finalizer(ctx: Dict[str, Any]) -> FinalizerChoice:
    pol = load_policy()
    scope = {
        "ctx": ctx.get("ctx", {}),
        "policy": ctx.get("policy", {}),
        "ui": ctx.get("ui", {}),
        "memory": ctx.get("memory", {}),
        "runner": ctx.get("runner", {}),
        "env": ctx.get("env", {}),
    }
    rules = pol.get("rules", []) if isinstance(pol, dict) else []
    for rule in rules:
        rid = str(rule.get("id", "rule"))
        if_cond = rule.get("if")
        if_all = rule.get("if_all")
        ok = False
        if isinstance(if_cond, list):
            ok = all(_eval_expr(x, scope) for x in if_cond)
        elif isinstance(if_cond, str):
            ok = _eval_expr(if_cond, scope)
        elif isinstance(if_all, list):
            ok = all(_eval_expr(x, scope) for x in if_all)
        else:
            ok = False
        if ok:
            choice_id = str(rule.get("choose", "EXEC_ANSWER"))
            ch = FinalizerChoice(id=choice_id, reason=rid)
            _append_trace({"finalizer": ch.id, "reason": ch.reason, "rule": rid})
            return ch
        # else_if chain
        else_if = rule.get("else_if")
        if isinstance(else_if, list):
            for er in else_if:
                er_id = str(er.get("id", f"{rid}.else_if"))
                e_if = er.get("if")
                e_if_all = er.get("if_all")
                eok = False
                if isinstance(e_if, list):
                    eok = all(_eval_expr(x, scope) for x in e_if)
                elif isinstance(e_if, str):
                    eok = _eval_expr(e_if, scope)
                elif isinstance(e_if_all, list):
                    eok = all(_eval_expr(x, scope) for x in e_if_all)
                if eok:
                    choice_id = str(er.get("choose", "EXEC_ANSWER"))
                    ch = FinalizerChoice(id=choice_id, reason=er_id)
                    _append_trace({"finalizer": ch.id, "reason": ch.reason, "rule": er_id})
                    return ch
    # fallback via priority or default
    order = pol.get("priority_order", []) if isinstance(pol, dict) else []
    choice_id = order[-1] if order else "EXEC_ANSWER"
    ch = FinalizerChoice(id=choice_id, reason="fallback")
    _append_trace({"finalizer": ch.id, "reason": ch.reason, "rule": "fallback"})
    return ch


