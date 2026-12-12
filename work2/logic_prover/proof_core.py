from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .axioms import axiom_a1, axiom_a2, axiom_a3, check_axiom
from .formulas import Formula, Impl


@dataclass(frozen=True)
class ProofStep:
    num: int
    formula: Formula
    reason: str
    deps: Tuple[int, ...] = ()
    comment: str = ""
    # Для шага DT хранится подвывод, в котором была временная гипотеза.
    subproof: Optional["Derivation"] = None
    discharged: Optional[Formula] = None


class Derivation:
    """Вывод из фиксированного набора гипотез с явными ссылками на MP."""

    def __init__(self, assumptions: Sequence[Formula] = ()) -> None:
        self.assumptions = tuple(assumptions)
        self.steps: List[ProofStep] = []
        self._indices: Dict[Formula, List[int]] = {}
        for assumption in self.assumptions:
            if assumption not in self._indices:
                self._append(assumption, "Hyp", (), "гипотеза")

    @property
    def conclusion(self) -> Formula:
        if not self.steps:
            raise ValueError("Пустое доказательство")
        return self.steps[-1].formula

    def _append(
        self,
        formula: Formula,
        reason: str,
        deps: Tuple[int, ...] = (),
        comment: str = "",
        subproof: Optional["Derivation"] = None,
        discharged: Optional[Formula] = None,
    ) -> int:
        num = len(self.steps) + 1
        self.steps.append(
            ProofStep(num, formula, reason, deps, comment, subproof, discharged)
        )
        self._indices.setdefault(formula, []).append(num)
        return num

    def add_hyp(self, formula: Formula) -> int:
        if formula not in self.assumptions:
            raise ValueError(f"Формула {formula} не входит в гипотезы")
        return self._indices[formula][0]

    def find(self, formula: Formula) -> int:
        indices = self._indices.get(formula)
        if not indices:
            raise ValueError(f"Формула {formula} ещё не выведена")
        return indices[-1]

    def add_axiom(self, formula: Formula, comment: str = "") -> int:
        name = check_axiom(formula)
        if name is None:
            raise ValueError(f"Формула не является экземпляром A1-A3: {formula}")
        return self._append(formula, name, (), comment)

    def add_mp(self, premise_num: int, implication_num: int, comment: str = "") -> int:
        if not (1 <= premise_num <= len(self.steps)):
            raise IndexError("Некорректная ссылка на посылку MP")
        if not (1 <= implication_num <= len(self.steps)):
            raise IndexError("Некорректная ссылка на импликацию MP")
        premise = self.steps[premise_num - 1].formula
        implication = self.steps[implication_num - 1].formula
        if not isinstance(implication, Impl) or implication.left != premise:
            raise ValueError(
                f"MP неприменим: из {premise} и {implication} нельзя получить заключение"
            )
        return self._append(implication.right, "MP", (premise_num, implication_num), comment)

    def merge(self, other: "Derivation") -> Dict[int, int]:
        """Добавляет вывод other; его гипотезы должны входить в текущий контекст."""
        if not set(other.assumptions).issubset(set(self.assumptions)):
            raise ValueError("Наборы гипотез выводов несовместимы")

        # Если заключение уже выведено в текущем контексте, повторно
        # копировать весь вспомогательный вывод не требуется.
        if other.conclusion in self._indices:
            return {len(other.steps): self.find(other.conclusion)}

        mapping: Dict[int, int] = {}
        for step in other.steps:
            if step.reason == "Hyp":
                mapping[step.num] = self.add_hyp(step.formula)
            elif step.reason in ("A1", "A2", "A3"):
                mapping[step.num] = self.add_axiom(step.formula, step.comment)
            elif step.reason == "MP":
                first, second = step.deps
                mapping[step.num] = self.add_mp(
                    mapping[first], mapping[second], step.comment
                )
            elif step.reason == "DT":
                if step.subproof is None or step.discharged is None:
                    raise ValueError("У шага DT отсутствует исходный подвывод")
                mapping[step.num] = self._append(
                    step.formula,
                    "DT",
                    (),
                    step.comment,
                    step.subproof,
                    step.discharged,
                )
            else:
                raise ValueError(f"Неизвестный тип шага: {step.reason}")
        return mapping

    def merge_unique(self, other: "Derivation") -> Dict[int, int]:
        """Объединяет вывод, повторно используя уже полученные формулы."""
        if not set(other.assumptions).issubset(set(self.assumptions)):
            raise ValueError("Наборы гипотез выводов несовместимы")

        mapping: Dict[int, int] = {}
        for step in other.steps:
            existing = self._indices.get(step.formula)
            if existing:
                mapping[step.num] = existing[-1]
                continue

            if step.reason == "Hyp":
                mapping[step.num] = self.add_hyp(step.formula)
            elif step.reason in ("A1", "A2", "A3"):
                mapping[step.num] = self.add_axiom(step.formula, step.comment)
            elif step.reason == "MP":
                first, second = step.deps
                mapping[step.num] = self.add_mp(
                    mapping[first], mapping[second], step.comment
                )
            elif step.reason == "DT":
                raise ValueError("merge_unique применяется только к выводам без DT")
            else:
                raise ValueError(f"Неизвестный тип шага: {step.reason}")
        return mapping

    def deduct(self, assumption: Formula) -> "Derivation":
        """Применяет теорему о дедукции как отдельный шаг DT.
        """
        if assumption not in self.assumptions:
            raise ValueError(f"Нельзя снять отсутствующую гипотезу {assumption}")

        assumptions = list(self.assumptions)
        index = len(assumptions) - 1 - assumptions[::-1].index(assumption)
        assumptions.pop(index)
        result = Derivation(assumptions)
        result._append(
            Impl(assumption, self.conclusion),
            "DT",
            (),
            f"теорема о дедукции: снята гипотеза {assumption}",
            subproof=self,
            discharged=assumption,
        )
        return result


def proof_step_count(derivation: Derivation) -> int:
    """Считает строки во всём дереве вывода, включая вложенные подвыводы DT."""
    total = 0
    for step in derivation.steps:
        total += 1
        if step.reason == "DT" and step.subproof is not None:
            total += proof_step_count(step.subproof)
    return total
