from __future__ import annotations

from typing import Dict

from .formulas import And, Formula, Impl, Not, Or, Var


def test_formulas() -> Dict[str, Formula]:
    """Исходные формулы A1-A11 из задания."""
    a, b, c = Var("A"), Var("B"), Var("C")
    return {
        "A1": Impl(a, Impl(b, a)),
        "A2": Impl(Impl(a, Impl(b, c)), Impl(Impl(a, b), Impl(a, c))),
        "A3": Impl(Impl(Not(b), Not(a)), Impl(Impl(Not(b), a), b)),
        "A4": Impl(And(a, b), a),
        "A5": Impl(And(a, b), b),
        "A6": Impl(a, Impl(b, And(a, b))),
        "A7": Impl(a, Or(a, b)),
        "A8": Impl(b, Or(a, b)),
        "A9": Impl(Impl(a, c), Impl(Impl(b, c), Impl(Or(a, b), c))),
        "A10": Impl(Not(a), Impl(a, b)),
        "A11": Or(a, Not(a)),
    }
