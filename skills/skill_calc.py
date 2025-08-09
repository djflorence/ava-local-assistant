# -*- coding: utf-8 -*-
import ast, math
from typing import Any, Dict, Tuple

# ---------- Safe math core ----------
_ALLOWED = {
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Num, ast.Constant,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.UAdd, ast.USub, ast.Call, ast.Name, ast.Load, ast.Tuple, ast.List
}
_SAFE: Dict[str, Any] = {
    # builtins
    "abs": abs, "round": round, "min": min, "max": max,
    # math consts
    "pi": math.pi, "e": math.e,
    # math funcs
    "floor": math.floor, "ceil": math.ceil, "sqrt": math.sqrt,
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
    "log": math.log, "log10": math.log10, "exp": math.exp,
    "degrees": math.degrees, "radians": math.radians,
}
class _SafeEval(ast.NodeVisitor):
    def visit(self, node):
        if type(node) not in _ALLOWED:
            raise ValueError(f"Unsupported expression: {type(node).__name__}")
        return super().visit(node)
    def eval(self, expr: str) -> Any:
        try:
            parsed = ast.parse(expr, mode="eval")
        except SyntaxError as e:
            raise ValueError(f"Syntax error: {e.msg}") from e
        return self.visit(parsed)
    def visit_Expression(self, node: ast.Expression): return self.visit(node.body)
    def visit_BinOp(self, node: ast.BinOp):
        l, r, o = self.visit(node.left), self.visit(node.right), node.op
        if isinstance(o, ast.Add): return l + r
        if isinstance(o, ast.Sub): return l - r
        if isinstance(o, ast.Mult): return l * r
        if isinstance(o, ast.Div): return l / r
        if isinstance(o, ast.FloorDiv): return l // r
        if isinstance(o, ast.Mod): return l % r
        if isinstance(o, ast.Pow): return l ** r
        raise ValueError("Unsupported operator")
    def visit_UnaryOp(self, node: ast.UnaryOp):
        v = self.visit(node.operand)
        if isinstance(node.op, ast.UAdd): return +v
        if isinstance(node.op, ast.USub): return -v
        raise ValueError("Unsupported unary operator")
    def visit_Call(self, node: ast.Call):
        if not isinstance(node.func, ast.Name): raise ValueError("Only simple function calls allowed")
        name = node.func.id
        if name not in _SAFE: raise ValueError(f"Function '{name}' is not allowed")
        fn = _SAFE[name]
        args = [self.visit(a) for a in node.args]
        kwargs = {}
        for kw in node.keywords or []:
            if kw.arg is None: raise ValueError("**kwargs not allowed")
            kwargs[kw.arg] = self.visit(kw.value)
        return fn(*args, **kwargs)
    def visit_Name(self, node: ast.Name):
        # constants only
        if node.id in _SAFE and isinstance(_SAFE[node.id], (int, float)): return _SAFE[node.id]
        raise ValueError(f"Unknown identifier: {node.id}")
    def visit_Tuple(self, node: ast.Tuple): return tuple(self.visit(e) for e in node.elts)
    def visit_List(self, node: ast.List): return [self.visit(e) for e in node.elts]
    def visit_Num(self, node: ast.Num): return node.n
    def visit_Constant(self, node: ast.Constant):
        if isinstance(node.value, (int, float)): return node.value
        raise ValueError("Only numeric constants are allowed")

# ---------- Skill implementation ----------
class Skill:
    name = "calc"
    version = "1.1"
    description = "Evaluate math expressions safely (aliases: /calculator, /math)."
    commands = ["/calc", "/calculator", "/math"]
    enabled = True

    def can_handle(self, command: str) -> bool:
        c = command.lower()
        return any(c.startswith(cmd) for cmd in self.commands)

    def help(self) -> str:
        return (
            "Usage: /calc <expression>\n"
            "Examples:\n"
            "  /calc 2*(3+4) + max(5,9)\n"
            "  /calc sqrt(16) + sin(pi/2)\n"
            "  /calc log(8, 2) + floor(5.8)\n"
        )

    def run(self, text: str, _ctx: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
        # strip the leading command token (supports aliases)
        parts = text.split(maxsplit=1)
        expr = parts[1] if len(parts) > 1 else ""
        expr = expr.strip()
        if not expr or expr.lower() in {"help", "-h", "--help"}:
            return (self.help(), {"ok": True})
        try:
            result = _SafeEval().eval(expr)
            return (f"🧮 `{expr}` = **{result}**", {"ok": True, "expr": expr, "result": result})
        except Exception as e:
            return (f"❌ calc error: {e}", {"ok": False, "error": str(e)})
