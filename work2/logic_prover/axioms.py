from __future__ import annotations

from typing import Optional

from .formulas import Formula, Impl, Not


def axiom_a1(x: Formula, y: Formula) -> Formula:
    return Impl(x, Impl(y, x))


def axiom_a2(x: Formula, y: Formula, z: Formula) -> Formula:
    return Impl(
        Impl(x, Impl(y, z)),
        Impl(Impl(x, y), Impl(x, z)),
    )


def axiom_a3(x: Formula, y: Formula) -> Formula:
    return Impl(
        Impl(Not(y), Not(x)),
        Impl(Impl(Not(y), x), y),
    )


def check_axiom(formula: Formula) -> Optional[str]:
    """Возвращает имя схемы аксиомы, если формула ей соответствует."""
    if isinstance(formula, Impl):
        x = formula.left
        tail = formula.right
        if isinstance(tail, Impl) and tail.right == x:
            return "A1"

        left = formula.left
        right = formula.right
        if isinstance(left, Impl) and isinstance(left.right, Impl):
            x2 = left.left
            y = left.right.left
            z = left.right.right
            expected = axiom_a2(x2, y, z)
            if formula == expected:
                return "A2"

        if isinstance(left, Impl) and isinstance(left.left, Not) and isinstance(left.right, Not):
            y = left.left.arg
            x3 = left.right.arg
            if formula == axiom_a3(x3, y):
                return "A3"
    return None
