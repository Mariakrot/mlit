from __future__ import annotations

from itertools import product
import re
from typing import Dict, List, Optional

from .formulas import And, Formula, Impl, Not, Or, Var


def eliminate_connectives(formula: Formula) -> Formula:
    """Заменяет ∧ и ∨ определениями через ¬ и →."""
    if isinstance(formula, Var):
        return formula
    if isinstance(formula, Not):
        return Not(eliminate_connectives(formula.arg))
    if isinstance(formula, Impl):
        return Impl(
            eliminate_connectives(formula.left),
            eliminate_connectives(formula.right),
        )
    if isinstance(formula, And):
        left = eliminate_connectives(formula.left)
        right = eliminate_connectives(formula.right)
        return Not(Impl(left, Not(right)))
    if isinstance(formula, Or):
        left = eliminate_connectives(formula.left)
        right = eliminate_connectives(formula.right)
        return Impl(Not(left), right)
    raise TypeError(f"Неизвестный тип формулы: {type(formula).__name__}")


def variables_in(formula: Formula) -> List[str]:
    names = set()

    def visit(node: Formula) -> None:
        if isinstance(node, Var):
            names.add(node.name)
        elif isinstance(node, Not):
            visit(node.arg)
        else:
            visit(node.left)
            visit(node.right)

    visit(formula)
    return sorted(names)


def evaluate(formula: Formula, valuation: Dict[str, bool]) -> bool:
    if isinstance(formula, Var):
        return valuation[formula.name]
    if isinstance(formula, Not):
        return not evaluate(formula.arg, valuation)
    if isinstance(formula, Impl):
        return (not evaluate(formula.left, valuation)) or evaluate(formula.right, valuation)
    if isinstance(formula, And):
        return evaluate(formula.left, valuation) and evaluate(formula.right, valuation)
    if isinstance(formula, Or):
        return evaluate(formula.left, valuation) or evaluate(formula.right, valuation)
    raise TypeError(f"Неизвестный тип формулы: {type(formula).__name__}")

def find_counterexample(formula: Formula) -> Optional[Dict[str, bool]]:
    names = variables_in(formula)
    for values in product([False, True], repeat=len(names)):
        valuation = dict(zip(names, values))
        if not evaluate(formula, valuation):
            return valuation
    return None

def formula_subexpressions(formula: Formula) -> List[Formula]:
    result: List[Formula] = []
    seen = set()

    def visit(node: Formula) -> None:
        if node in seen:
            return
        seen.add(node)
        result.append(node)
        if isinstance(node, Not):
            visit(node.arg)
        elif isinstance(node, (Impl, And, Or)):
            visit(node.left)
            visit(node.right)

    visit(formula)
    return result


def _formula_size(formula: Formula) -> int:
    if isinstance(formula, Var):
        return 1
    if isinstance(formula, Not):
        return 1 + _formula_size(formula.arg)
    return 1 + _formula_size(formula.left) + _formula_size(formula.right)

TOKEN_RE = re.compile(r"\s*(->|→|¬|!|~|∧|&|∨|\||\(|\)|[A-Za-zА-Яа-яЁё_][A-Za-zА-Яа-яЁё_0-9]*)")


class FormulaParser:
    def __init__(self, source: str) -> None:
        self.tokens = TOKEN_RE.findall(source)
        residue = TOKEN_RE.sub("", source)
        if residue.strip():
            raise ValueError(f"Не удалось разобрать фрагмент: {residue.strip()}")
        self.position = 0

    def peek(self) -> Optional[str]:
        if self.position >= len(self.tokens):
            return None
        return self.tokens[self.position]

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise ValueError("Неожиданный конец формулы")
        self.position += 1
        return token

    def parse(self) -> Formula:
        formula = self.parse_implication()
        if self.peek() is not None:
            raise ValueError(f"Лишний символ: {self.peek()}")
        return formula

    def parse_implication(self) -> Formula:
        left = self.parse_or()
        if self.peek() in ("→", "->"):
            self.take()
            return Impl(left, self.parse_implication())
        return left

    def parse_or(self) -> Formula:
        left = self.parse_and()
        while self.peek() in ("∨", "|"):
            self.take()
            left = Or(left, self.parse_and())
        return left

    def parse_and(self) -> Formula:
        left = self.parse_unary()
        while self.peek() in ("∧", "&"):
            self.take()
            left = And(left, self.parse_unary())
        return left

    def parse_unary(self) -> Formula:
        if self.peek() in ("¬", "!", "~"):
            self.take()
            return Not(self.parse_unary())
        if self.peek() == "(":
            self.take()
            formula = self.parse_implication()
            if self.take() != ")":
                raise ValueError("Ожидалась закрывающая скобка")
            return formula
        token = self.take()
        if token in ("→", "->", "∧", "&", "∨", "|", ")"):
            raise ValueError(f"Ожидалась переменная, получено: {token}")
        return Var(token)


def parse_formula(source: str) -> Formula:
    return FormulaParser(source).parse()
