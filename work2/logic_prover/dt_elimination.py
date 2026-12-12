from __future__ import annotations

from typing import Dict, Optional, Sequence

from .axioms import axiom_a1, axiom_a2
from .formulas import Formula, Impl
from .proof_core import Derivation
from .derived_theorems import prove_identity


def _existing_line(derivation: Derivation, formula: Formula) -> Optional[int]:
    indices = derivation._indices.get(formula)
    return indices[-1] if indices else None


def _add_axiom_unique(
    derivation: Derivation, formula: Formula, comment: str = ""
) -> int:
    existing = _existing_line(derivation, formula)
    if existing is not None:
        return existing
    return derivation.add_axiom(formula, comment)


def _add_mp_unique(
    derivation: Derivation,
    premise_line: int,
    implication_line: int,
    comment: str = "",
) -> int:
    implication = derivation.steps[implication_line - 1].formula
    if not isinstance(implication, Impl):
        raise ValueError("Для MP второй ссылкой должна быть импликация")
    existing = _existing_line(derivation, implication.right)
    if existing is not None:
        return existing
    return derivation.add_mp(premise_line, implication_line, comment)


def _trim_derivation(derivation: Derivation, last_line: int) -> Derivation:
    """Оставляет только префикс вывода до указанной строки включительно."""
    derivation.steps = derivation.steps[:last_line]
    derivation._indices = {}
    for step in derivation.steps:
        derivation._indices.setdefault(step.formula, []).append(step.num)
    return derivation


def _lift_formula(
    derivation: Derivation,
    formula: Formula,
    source_line: int,
    assumption: Formula,
) -> int:
    """Из X выводит assumption → X по A1 и MP, переиспользуя готовые строки."""
    target = Impl(assumption, formula)
    existing = _existing_line(derivation, target)
    if existing is not None:
        return existing

    axiom_line = _add_axiom_unique(
        derivation,
        axiom_a1(formula, assumption),
        "A1: перенос формулы под импликацию",
    )
    return _add_mp_unique(
        derivation,
        source_line,
        axiom_line,
        "введение импликации по A1 и MP",
    )


def _eliminate_one_dt(
    subproof: Derivation,
    discharged: Formula,
    outer_assumptions: Sequence[Formula],
) -> Derivation:
    """Из доказательства B при Γ,A строит доказательство A→B при Γ."""
    if any(step.reason == "DT" for step in subproof.steps):
        raise ValueError("Перед раскрытием DT внутренние применения DT должны быть раскрыты")

    outer_assumptions = tuple(outer_assumptions)
    result = Derivation(outer_assumptions)
    translated: Dict[int, int] = {}

    for step in subproof.steps:
        lifted_formula = Impl(discharged, step.formula)
        already_lifted = _existing_line(result, lifted_formula)
        if already_lifted is not None:
            translated[step.num] = already_lifted
            continue

        if step.reason == "Hyp":
            if step.formula == discharged:
                # Для снятой гипотезы A используем теорему A→A.
                identity = prove_identity(discharged)
                identity_map = result.merge_unique(identity)
                translated[step.num] = identity_map[len(identity.steps)]
            else:
                # Остальные гипотезы принадлежат Γ.
                base_line = result.add_hyp(step.formula)
                translated[step.num] = _lift_formula(
                    result, step.formula, base_line, discharged
                )

        elif step.reason in ("A1", "A2", "A3"):
            base_line = _add_axiom_unique(result, step.formula, step.comment)
            translated[step.num] = _lift_formula(
                result, step.formula, base_line, discharged
            )

        elif step.reason == "MP":
            if len(step.deps) != 2:
                raise ValueError(f"Некорректный MP в исходном подвыводе, строка {step.num}")
            premise_num, implication_num = step.deps
            premise_formula = subproof.steps[premise_num - 1].formula
            implication_formula = subproof.steps[implication_num - 1].formula
            if not isinstance(implication_formula, Impl):
                raise ValueError(f"В строке {implication_num} ожидалась импликация")

            # Из A→(X→Y) и A→X по экземпляру A2 выводим A→Y.
            lifted_implication = translated[implication_num]
            lifted_premise = translated[premise_num]
            a2_line = _add_axiom_unique(
                result,
                axiom_a2(discharged, premise_formula, step.formula),
                "A2: композиция импликаций",
            )
            intermediate_formula = Impl(
                Impl(discharged, premise_formula),
                Impl(discharged, step.formula),
            )
            intermediate = _add_mp_unique(
                result,
                lifted_implication,
                a2_line,
                "первое применение MP по A2",
            )
            # Уточняем, что переиспользованная строка — именно нужная формула.
            if result.steps[intermediate - 1].formula != intermediate_formula:
                intermediate = result.find(intermediate_formula)
            translated[step.num] = _add_mp_unique(
                result,
                lifted_premise,
                intermediate,
                "второе применение MP по A2",
            )

        else:
            raise ValueError(
                f"Невозможно раскрыть шаг {step.num}: неизвестная причина {step.reason}"
            )

    expected = Impl(discharged, subproof.conclusion)
    final_line = _existing_line(result, expected)
    if final_line is None:
        raise ValueError(f"Ошибка раскрытия DT: не получено {expected}")
    return _trim_derivation(result, final_line)


def eliminate_all_dt(derivation: Derivation) -> Derivation:
    """Рекурсивно раскрывает все DT; в результате остаются только A1-A3 и MP."""
    result = Derivation(derivation.assumptions)
    translated: Dict[int, int] = {}

    for step in derivation.steps:
        existing = _existing_line(result, step.formula)
        if existing is not None:
            translated[step.num] = existing
            continue

        if step.reason == "Hyp":
            translated[step.num] = result.add_hyp(step.formula)

        elif step.reason in ("A1", "A2", "A3"):
            translated[step.num] = result.add_axiom(step.formula, step.comment)

        elif step.reason == "MP":
            first, second = step.deps
            translated[step.num] = result.add_mp(
                translated[first], translated[second], step.comment
            )

        elif step.reason == "DT":
            if step.subproof is None or step.discharged is None:
                raise ValueError(f"У шага DT {step.num} отсутствует подвывод")

            expanded_subproof = eliminate_all_dt(step.subproof)
            transformed = _eliminate_one_dt(
                expanded_subproof,
                step.discharged,
                derivation.assumptions,
            )
            mapping = result.merge_unique(transformed)
            translated[step.num] = mapping[len(transformed.steps)]

        else:
            raise ValueError(f"Неизвестный тип шага доказательства: {step.reason}")

    if not derivation.steps:
        return result
    final_line = translated[derivation.steps[-1].num]
    return _trim_derivation(result, final_line)
