from __future__ import annotations

from collections import Counter
from typing import Dict, List, Tuple

from .axioms import check_axiom
from .formulas import And, Formula, Impl, Not, Or, Var
from .proof_core import Derivation


class FormulaFormatter:
    """Печатает большие формулы через однозначные сокращения F1, F2, ... ."""

    def __init__(self, threshold: int = 12) -> None:
        self.threshold = threshold
        self._sizes: Dict[int, int] = {}
        self._aliases: Dict[int, str] = {}
        self.definitions: List[Tuple[str, str]] = []

    def _size(self, formula: Formula) -> int:
        key = id(formula)
        if key in self._sizes:
            return self._sizes[key]
        if isinstance(formula, Var):
            value = 1
        elif isinstance(formula, Not):
            value = 1 + self._size(formula.arg)
        else:
            value = 1 + self._size(formula.left) + self._size(formula.right)
        self._sizes[key] = value
        return value

    def _render_body(self, formula: Formula) -> str:
        if isinstance(formula, Var):
            return formula.name
        if isinstance(formula, Not):
            arg = self.render(formula.arg)
            if isinstance(formula.arg, (Var, Not)) or arg.startswith("⟦"):
                return f"¬{arg}"
            return f"¬({arg})"
        if isinstance(formula, Impl):
            return f"({self.render(formula.left)} → {self.render(formula.right)})"
        if isinstance(formula, And):
            return f"({self.render(formula.left)} ∧ {self.render(formula.right)})"
        if isinstance(formula, Or):
            return f"({self.render(formula.left)} ∨ {self.render(formula.right)})"
        raise TypeError(f"Неизвестный тип формулы: {type(formula).__name__}")

    def render(self, formula: Formula) -> str:
        key = id(formula)
        existing = self._aliases.get(key)
        if existing is not None:
            return existing
        if self._size(formula) <= self.threshold or isinstance(formula, Var):
            return self._render_body(formula)

        alias = f"⟦{len(self._aliases) + 1}⟧"
        self._aliases[key] = alias
        definition = self._render_body(formula)
        self.definitions.append((alias, definition))
        return alias

    def prepare(self, derivation: Derivation) -> None:
        visited = set()

        def visit(current: Derivation) -> None:
            if id(current) in visited:
                return
            visited.add(id(current))
            for step in current.steps:
                self.render(step.formula)
                if step.discharged is not None:
                    self.render(step.discharged)
                if step.subproof is not None:
                    visit(step.subproof)

        visit(derivation)


def _print_derivation(
    derivation: Derivation,
    formatter: FormulaFormatter,
    indent: str = "",
) -> None:
    for step in derivation.steps:
        formula_text = formatter.render(step.formula)
        if step.reason == "MP":
            source = f"MP из строк {step.deps[0]} и {step.deps[1]}"
        elif step.reason == "Hyp":
            source = "гипотеза"
        elif step.reason == "DT":
            source = f"DT: снятие гипотезы {formatter.render(step.discharged)}"
        else:
            source = step.reason

        print(f"{indent}{step.num:6d}. {formula_text}    [{source}]")

        if step.reason == "DT" and step.subproof is not None:
            print(
                f"{indent}       Подвывод при гипотезе "
                f"{formatter.render(step.discharged)}:"
            )
            _print_derivation(step.subproof, formatter, indent + "         ")


def verify_proof(derivation: Derivation, print_steps: bool = True) -> bool:
    """Проверяет аксиомы, MP и корректность применения теоремы о дедукции."""
    assumptions = set(derivation.assumptions)
    correct = True

    for step in derivation.steps:
        if step.reason == "Hyp":
            if step.formula not in assumptions:
                correct = False
        elif step.reason in ("A1", "A2", "A3"):
            if check_axiom(step.formula) != step.reason:
                correct = False
        elif step.reason == "MP":
            if len(step.deps) != 2:
                correct = False
                continue
            first_num, second_num = step.deps
            if not (1 <= first_num < step.num and 1 <= second_num < step.num):
                correct = False
                continue
            premise = derivation.steps[first_num - 1].formula
            implication = derivation.steps[second_num - 1].formula
            if not isinstance(implication, Impl):
                correct = False
            elif implication.left != premise or implication.right != step.formula:
                correct = False
        elif step.reason == "DT":
            if step.subproof is None or step.discharged is None:
                correct = False
                continue
            if step.formula != Impl(step.discharged, step.subproof.conclusion):
                correct = False
                continue

            required = Counter(step.subproof.assumptions)
            available = Counter(derivation.assumptions)
            available[step.discharged] += 1
            if any(required[item] > available[item] for item in required):
                correct = False
                continue
            if not verify_proof(step.subproof, print_steps=False):
                correct = False
        else:
            correct = False

    if print_steps:
        formatter = FormulaFormatter()
        formatter.prepare(derivation)
        if formatter.definitions:
            print("\nОбозначения для повторяющихся/длинных подформул:")
            for name, definition in formatter.definitions:
                print(f"  {name} := {definition}")
            print("\nШаги доказательства:")
        _print_derivation(derivation, formatter)
        print("\nПроверка:", "доказательство корректно" if correct else "обнаружена ошибка")
        if derivation.assumptions:
            print("Непустые гипотезы:", ", ".join(map(str, derivation.assumptions)))
        else:
            print("Гипотез нет.")
        print("Заключение:", derivation.conclusion)
    return correct
