from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .axioms import axiom_a1, axiom_a2, axiom_a3, check_axiom
from .formula_utils import (
    evaluate,
    formula_subexpressions,
    _formula_size,
)
from .formulas import Formula, Impl, Not, Var
from .proof_core import Derivation
from .derived_theorems import (
    prove_identity,
    prove_case_elimination,
    prove_contrapositive,
    prove_dne,
    prove_dni,
    prove_explosion,
)


def derive_signed(
    formula: Formula,
    valuation: Dict[str, bool],
    assumptions: Sequence[Formula],
) -> Derivation:
    """Выводит F, если F истинна, и ¬F, если F ложна при valuation."""
    d = Derivation(assumptions)

    if isinstance(formula, Var):
        literal = formula if valuation[formula.name] else Not(formula)
        # Повторяем гипотезу последней строкой, чтобы заключение вывода
        # не зависело от порядка остальных гипотез в контексте.
        d._append(literal, "Hyp", (), "литерал текущей оценки")
        return d

    if isinstance(formula, Not):
        child_value = evaluate(formula.arg, valuation)
        child_proof = derive_signed(formula.arg, valuation, assumptions)
        child_map = d.merge(child_proof)
        child_line = child_map[len(child_proof.steps)]

        if not child_value:
            return d  # Уже получено ¬A, то есть исходная формула ¬A.

        dni = prove_dni(formula.arg)
        dni_map = d.merge(dni)
        dni_line = dni_map[len(dni.steps)]
        d.add_mp(child_line, dni_line, "введение двойного отрицания")
        return d

    if isinstance(formula, Impl):
        left_value = evaluate(formula.left, valuation)
        right_value = evaluate(formula.right, valuation)

        if not left_value:
            left_proof = derive_signed(formula.left, valuation, assumptions)
            left_map = d.merge(left_proof)
            not_left_line = left_map[len(left_proof.steps)]

            explosion = prove_explosion(formula.left, formula.right)
            explosion_map = d.merge(explosion)
            explosion_line = explosion_map[len(explosion.steps)]
            d.add_mp(not_left_line, explosion_line, "случай ложной посылки импликации")
            return d

        if right_value:
            right_proof = derive_signed(formula.right, valuation, assumptions)
            right_map = d.merge(right_proof)
            right_line = right_map[len(right_proof.steps)]
            a1 = d.add_axiom(
                axiom_a1(formula.right, formula.left),
                "A1: B → (A → B)",
            )
            d.add_mp(right_line, a1, "случай истинного заключения импликации")
            return d

        left_proof = derive_signed(formula.left, valuation, assumptions)
        left_map = d.merge(left_proof)
        left_line = left_map[len(left_proof.steps)]

        right_proof = derive_signed(formula.right, valuation, assumptions)
        right_map = d.merge(right_proof)
        not_right_line = right_map[len(right_proof.steps)]

        # Доказываем ¬(A→B) с помощью A3.
        double_not_implication = Not(Not(formula))
        temporary = Derivation(tuple(assumptions) + (double_not_implication,))
        h_double_not = temporary.add_hyp(double_not_implication)
        h_left = temporary.add_hyp(formula.left)

        dne_implication = prove_dne(formula)
        dne_map = temporary.merge(dne_implication)
        dne_line = dne_map[len(dne_implication.steps)]
        implication_line = temporary.add_mp(h_double_not, dne_line)
        temporary.add_mp(h_left, implication_line)

        discharged = temporary.deduct(double_not_implication)
        discharged_map = d.merge(discharged)
        double_not_to_right = discharged_map[len(discharged.steps)]

        lift_not_right = d.add_axiom(
            axiom_a1(Not(formula.right), double_not_implication),
            "A1: ¬B → (¬¬(A→B) → ¬B)",
        )
        double_not_to_not_right = d.add_mp(not_right_line, lift_not_right)

        a3 = d.add_axiom(
            axiom_a3(formula.right, Not(formula)),
            "A3: из ¬¬(A→B) → ¬B и ¬¬(A→B) → B выводится ¬(A→B)",
        )
        intermediate = d.add_mp(double_not_to_not_right, a3)
        d.add_mp(double_not_to_right, intermediate)
        return d

    # До этого места связки уже должны быть заменены.
    raise ValueError("Сначала замените конъюнкцию и дизъюнкцию через eliminate_connectives")


def prove_by_cases(
    formula: Formula,
    variable_names: Sequence[str],
    index: int = 0,
    assumptions: Sequence[Formula] = (),
    valuation: Optional[Dict[str, bool]] = None,
) -> Derivation:
    """Строит доказательство формулы, последовательно разбирая значения переменных."""
    if valuation is None:
        valuation = {}

    if index == len(variable_names):
        if not evaluate(formula, valuation):
            raise ValueError("Формула не является тавтологией")
        return derive_signed(formula, valuation, assumptions)

    name = variable_names[index]
    variable = Var(name)

    positive_valuation = dict(valuation)
    positive_valuation[name] = True
    positive = prove_by_cases(
        formula,
        variable_names,
        index + 1,
        tuple(assumptions) + (variable,),
        positive_valuation,
    )
    positive_discharged = positive.deduct(variable)

    negative_literal = Not(variable)
    negative_valuation = dict(valuation)
    negative_valuation[name] = False
    negative = prove_by_cases(
        formula,
        variable_names,
        index + 1,
        tuple(assumptions) + (negative_literal,),
        negative_valuation,
    )
    negative_discharged = negative.deduct(negative_literal)

    result = Derivation(assumptions)
    positive_map = result.merge(positive_discharged)
    negative_map = result.merge(negative_discharged)

    case_lemma = prove_case_elimination(variable, formula)
    lemma_map = result.merge(case_lemma)
    lemma_line = lemma_map[len(case_lemma.steps)]

    first_mp = result.add_mp(
        positive_map[len(positive_discharged.steps)],
        lemma_line,
        "объединение положительного и отрицательного случаев",
    )
    result.add_mp(
        negative_map[len(negative_discharged.steps)],
        first_mp,
        "объединение положительного и отрицательного случаев",
    )
    return result
class ProofSearchFailure(Exception):
    pass
def prove_from_assumptions(
    goal: Formula,
    assumptions: Sequence[Formula] = (),
    depth: int = 0,
    path: Optional[set] = None,
) -> Derivation:
    """Целевой поиск вывода из гипотез с использованием A1-A3 и DT."""
    if path is None:
        path = set()
    if depth > 12:
        raise ProofSearchFailure("превышена глубина поиска")

    assumptions = tuple(assumptions)
    state = (goal, assumptions)
    if state in path:
        raise ProofSearchFailure("обнаружен цикл поиска")
    path = set(path)
    path.add(state)

    # 1. Гипотеза.
    if goal in assumptions:
        d = Derivation(assumptions)
        d._append(goal, "Hyp", (), "использована гипотеза")
        return d

    # 2. Формула является экземпляром одной из исходных аксиом.
    axiom_name = check_axiom(goal)
    if axiom_name is not None:
        d = Derivation(assumptions)
        d.add_axiom(goal, f"Формула является экземпляром {axiom_name}")
        return d

    # 3. Часто используемые общие теоремы.
    if isinstance(goal, Impl):
        left, right = goal.left, goal.right
        if left == right:
            d = Derivation(assumptions)
            d.merge(prove_identity(left))
            return d
        if isinstance(left, Not) and isinstance(right, Impl) and right.left == left.arg:
            d = Derivation(assumptions)
            d.merge(prove_explosion(left.arg, right.right))
            return d
        if left == Not(Not(right)):
            d = Derivation(assumptions)
            d.merge(prove_dne(right))
            return d
        if right == Not(Not(left)):
            d = Derivation(assumptions)
            d.merge(prove_dni(left))
            return d
        if (
            isinstance(left, Impl)
            and isinstance(right, Impl)
            and right.left == Not(left.right)
            and right.right == Not(left.left)
        ):
            d = Derivation(assumptions)
            d.merge(prove_contrapositive(left.left, left.right))
            return d

    # Противоречие X и ¬X в гипотезах позволяет сразу применить A3.
    contradiction_candidates: List[Formula] = []
    for source in (goal,) + assumptions:
        contradiction_candidates.extend(formula_subexpressions(source))
    for candidate in contradiction_candidates:
        if candidate in assumptions and Not(candidate) in assumptions:
            d = Derivation(assumptions)
            not_goal = Not(goal)
            lift_not = d.add_axiom(
                axiom_a1(Not(candidate), not_goal),
                "A1: ¬X → (¬C → ¬X)",
            )
            premise1 = d.add_mp(d.add_hyp(Not(candidate)), lift_not)
            lift_pos = d.add_axiom(
                axiom_a1(candidate, not_goal),
                "A1: X → (¬C → X)",
            )
            premise2 = d.add_mp(d.add_hyp(candidate), lift_pos)
            a3 = d.add_axiom(axiom_a3(candidate, goal), "A3: применение принципа противоречия")
            intermediate = d.add_mp(premise1, a3)
            d.add_mp(premise2, intermediate)
            return d

    # 4. Разбор двух случаев: из A→C, B→C и ¬A→B выводим C.
    for first_imp in assumptions:
        if not isinstance(first_imp, Impl) or first_imp.right != goal:
            continue
        variable = first_imp.left
        for second_imp in assumptions:
            if not isinstance(second_imp, Impl) or second_imp.right != goal:
                continue
            alternative = second_imp.left
            bridge = Impl(Not(variable), alternative)
            if bridge not in assumptions:
                continue

            d = Derivation(assumptions)
            first_line = d.add_hyp(first_imp)
            second_line = d.add_hyp(second_imp)
            bridge_line = d.add_hyp(bridge)

            lift_second = d.add_axiom(
                axiom_a1(second_imp, Not(variable)),
                "A1: перенос B→C под условие ¬A",
            )
            not_variable_to_second = d.add_mp(second_line, lift_second)
            composition = d.add_axiom(
                axiom_a2(Not(variable), alternative, goal),
                "A2: композиция ¬A→B и B→C",
            )
            intermediate = d.add_mp(not_variable_to_second, composition)
            not_variable_to_goal = d.add_mp(bridge_line, intermediate)

            cases = prove_case_elimination(variable, goal)
            cases_map = d.merge(cases)
            cases_line = cases_map[len(cases.steps)]
            first_case = d.add_mp(first_line, cases_line)
            d.add_mp(not_variable_to_goal, first_case, "разбор случаев по A3")
            return d

    # Modus ponens с импликациями из контекста. Сначала пробуем те импликации, у которых основание уже есть или получается в один шаг.
    mp_candidates = [
        assumption for assumption in assumptions
        if isinstance(assumption, Impl) and assumption.right == goal
    ]

    def easy_closure() -> set:
        known = set(assumptions)
        changed = True
        while changed:
            changed = False
            current = list(known)
            for item in current:
                if isinstance(item, Impl) and item.left in known and item.right not in known:
                    known.add(item.right)
                    changed = True
                if isinstance(item, Impl) and Not(item.right) in known and Not(item.left) not in known:
                    known.add(Not(item.left))
                    changed = True
                if isinstance(item, Not) and isinstance(item.arg, Not):
                    positive = item.arg.arg
                    if positive not in known:
                        known.add(positive)
                        changed = True
                if not isinstance(item, Not):
                    double_negative = Not(Not(item))
                    if double_negative not in known:
                        known.add(double_negative)
                        changed = True
        return known

    closure = easy_closure()

    def mp_priority(implication: Impl) -> int:
        return 0 if implication.left in closure else 1

    mp_candidates.sort(key=mp_priority)
    for assumption in mp_candidates:
        if isinstance(assumption, Impl) and assumption.right == goal:
            try:
                antecedent_proof = prove_from_assumptions(
                    assumption.left, assumptions, depth + 1, path
                )
                d = Derivation(assumptions)
                antecedent_map = d.merge(antecedent_proof)
                implication_line = d.add_hyp(assumption)
                d.add_mp(
                    antecedent_map[len(antecedent_proof.steps)],
                    implication_line,
                    "Modus ponens с гипотезой",
                )
                return d
            except (ProofSearchFailure, ValueError):
                pass

    # Контрапозиция: из X→Y и ¬Y получаем ¬X.
    if isinstance(goal, Not):
        for implication in assumptions:
            if isinstance(implication, Impl) and implication.left == goal.arg:
                not_right = Not(implication.right)
                try:
                    not_right_proof = prove_from_assumptions(
                        not_right, assumptions, depth + 1, path
                    )
                    d = Derivation(assumptions)
                    contra = prove_contrapositive(implication.left, implication.right)
                    contra_map = d.merge(contra)
                    contra_line = contra_map[len(contra.steps)]
                    implication_line = d.add_hyp(implication)
                    intermediate = d.add_mp(implication_line, contra_line)
                    not_right_map = d.merge(not_right_proof)
                    d.add_mp(
                        not_right_map[len(not_right_proof.steps)],
                        intermediate,
                        "контрапозиция",
                    )
                    return d
                except (ProofSearchFailure, ValueError, RecursionError):
                    pass

    # Снятие двойного отрицания и его введение.
    if isinstance(goal, Not) and isinstance(goal.arg, Not):
        positive = goal.arg.arg
        if positive in assumptions:
            d = Derivation(assumptions)
            dni = prove_dni(positive)
            dni_map = d.merge(dni)
            dni_line = dni_map[len(dni.steps)]
            positive_line = d.add_hyp(positive)
            d.add_mp(positive_line, dni_line)
            return d

    if Not(Not(goal)) in assumptions:
        d = Derivation(assumptions)
        dne = prove_dne(goal)
        dne_map = d.merge(dne)
        dne_line = dne_map[len(dne.steps)]
        double_negation_line = d.add_hyp(Not(Not(goal)))
        d.add_mp(double_negation_line, dne_line)
        return d

    # Прямой вывод по импликациям, встречающимся в подформулах гипотез.
    implication_sources: List[Formula] = []
    seen_implications = set()
    for source in assumptions:
        for candidate in formula_subexpressions(source):
            if isinstance(candidate, Impl) and candidate not in seen_implications:
                seen_implications.add(candidate)
                implication_sources.append(candidate)
    for implication in implication_sources:
        if implication.right == goal:
            try:
                source_proof = prove_from_assumptions(
                    implication, assumptions, depth + 1, path
                )
                antecedent_proof = prove_from_assumptions(
                    implication.left, assumptions, depth + 1, path
                )
                d = Derivation(assumptions)
                source_map = d.merge(source_proof)
                antecedent_map = d.merge(antecedent_proof)
                d.add_mp(
                    antecedent_map[len(antecedent_proof.steps)],
                    source_map[len(source_proof.steps)],
                    "Modus ponens",
                )
                return d
            except (ProofSearchFailure, ValueError, RecursionError):
                pass

    # Введение импликации (теорема о дедукции).
    if isinstance(goal, Impl):
        subproof = prove_from_assumptions(
            goal.right,
            assumptions + (goal.left,),
            depth + 1,
            path,
        )
        return subproof.deduct(goal.left)

    # 9. Доказательство от противного.
    extended = assumptions + (Not(goal),)
    candidates: List[Formula] = []
    seen_candidates = set()
    all_subexpressions = set()
    for source in (goal,) + assumptions:
        for candidate in formula_subexpressions(source):
            all_subexpressions.add(candidate)
            if candidate in (goal, Not(goal)) or candidate in seen_candidates:
                continue
            seen_candidates.add(candidate)
            candidates.append(candidate)

    def candidate_priority(item: Formula) -> Tuple[int, int]:
        opposite = Not(item)
        if item in assumptions and opposite in assumptions:
            priority = 0
        elif opposite in assumptions:
            priority = 1
        elif opposite in all_subexpressions:
            priority = 2
        elif isinstance(item, Not) and item.arg in assumptions:
            priority = 3
        elif item in assumptions:
            priority = 4
        else:
            priority = 5
        return priority, _formula_size(item)

    candidates.sort(key=candidate_priority)

    for candidate in candidates:
        try:
            positive = prove_from_assumptions(candidate, extended, depth + 1, path)
            negative = prove_from_assumptions(Not(candidate), extended, depth + 1, path)
            positive_discharged = positive.deduct(Not(goal))
            negative_discharged = negative.deduct(Not(goal))

            d = Derivation(assumptions)
            positive_map = d.merge(positive_discharged)
            negative_map = d.merge(negative_discharged)
            a3 = d.add_axiom(
                axiom_a3(candidate, goal),
                "A3: доказательство от противного",
            )
            first = d.add_mp(
                negative_map[len(negative_discharged.steps)],
                a3,
                "первое следствие: ¬C → ¬X",
            )
            d.add_mp(
                positive_map[len(positive_discharged.steps)],
                first,
                "второе следствие: ¬C → X",
            )
            return d
        except (ProofSearchFailure, ValueError, RecursionError):
            continue

    # В последнюю очередь пробуем получить ¬¬C и применить DNE.
    if not isinstance(goal, (Not, Impl)) and Not(Not(goal)) not in assumptions:
        try:
            double_negation_proof = prove_from_assumptions(
                Not(Not(goal)), assumptions, depth + 1, path
            )
            d = Derivation(assumptions)
            double_negation_map = d.merge(double_negation_proof)
            dne = prove_dne(goal)
            dne_map = d.merge(dne)
            d.add_mp(
                double_negation_map[len(double_negation_proof.steps)],
                dne_map[len(dne.steps)],
                "снятие двойного отрицания",
            )
            return d
        except (ProofSearchFailure, ValueError, RecursionError):
            pass

    raise ProofSearchFailure(f"не удалось вывести {goal} из заданных гипотез")
