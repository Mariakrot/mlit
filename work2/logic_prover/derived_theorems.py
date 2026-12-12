from __future__ import annotations

from functools import lru_cache

from .axioms import axiom_a1, axiom_a2, axiom_a3
from .formulas import Formula, Impl, Not
from .proof_core import Derivation


def prove_identity(formula: Formula) -> Derivation:
    """Выводит формулу X → X."""
    d = Derivation()
    xx = Impl(formula, formula)
    line1 = d.add_axiom(
        axiom_a1(formula, xx),
        f"A1: {formula} → (({formula} → {formula}) → {formula})",
    )
    line2 = d.add_axiom(
        axiom_a1(formula, formula),
        f"A1: {formula} → ({formula} → {formula})",
    )
    line3 = d.add_axiom(
        axiom_a2(formula, xx, formula),
        "A2: схема для вывода X → X",
    )
    line4 = d.add_mp(line1, line3)
    d.add_mp(line2, line4)
    return d


@lru_cache(maxsize=None)
def prove_dne(formula: Formula) -> Derivation:
    """Выводит закон снятия двойного отрицания: ¬¬X → X."""
    double_negation = Not(Not(formula))
    d = Derivation([double_negation])
    h = d.add_hyp(double_negation)

    a1 = d.add_axiom(
        axiom_a1(double_negation, Not(formula)),
        "A1: ¬¬X → (¬X → ¬¬X)",
    )
    first_premise = d.add_mp(h, a1)

    identity = prove_identity(Not(formula))
    identity_map = d.merge(identity)
    second_premise = identity_map[len(identity.steps)]

    a3 = d.add_axiom(
        axiom_a3(Not(formula), formula),
        "A3: X=¬X, Y=X",
    )
    intermediate = d.add_mp(first_premise, a3)
    d.add_mp(second_premise, intermediate)
    return d.deduct(double_negation)


@lru_cache(maxsize=None)
def prove_dni(formula: Formula) -> Derivation:
    """Выводит введение двойного отрицания: X → ¬¬X."""
    d = Derivation([formula])
    h = d.add_hyp(formula)
    triple_negation = Not(Not(Not(formula)))

    dne_not_formula = prove_dne(Not(formula))
    dne_map = d.merge(dne_not_formula)
    first_premise = dne_map[len(dne_not_formula.steps)]  # ¬¬¬X → ¬X

    a1 = d.add_axiom(
        axiom_a1(formula, triple_negation),
        "A1: X → (¬¬¬X → X)",
    )
    second_premise = d.add_mp(h, a1)

    a3 = d.add_axiom(
        axiom_a3(formula, Not(Not(formula))),
        "A3: вывод ¬¬X из двух следствий ¬¬¬X",
    )
    intermediate = d.add_mp(first_premise, a3)
    d.add_mp(second_premise, intermediate)
    return d.deduct(formula)


@lru_cache(maxsize=None)
def prove_explosion(left: Formula, right: Formula) -> Derivation:
    """Выводит ¬X → (X → Y)."""
    not_left = Not(left)
    not_right = Not(right)
    d = Derivation([not_left, left])
    h_not_left = d.add_hyp(not_left)
    h_left = d.add_hyp(left)

    ax1_left = d.add_axiom(
        axiom_a1(not_left, not_right),
        "A1: ¬X → (¬Y → ¬X)",
    )
    premise1 = d.add_mp(h_not_left, ax1_left)

    ax1_right = d.add_axiom(
        axiom_a1(left, not_right),
        "A1: X → (¬Y → X)",
    )
    premise2 = d.add_mp(h_left, ax1_right)

    a3 = d.add_axiom(axiom_a3(left, right), "A3: из X и ¬X выводится Y")
    intermediate = d.add_mp(premise1, a3)
    d.add_mp(premise2, intermediate)

    return d.deduct(left).deduct(not_left)


@lru_cache(maxsize=None)
def prove_contrapositive(left: Formula, right: Formula) -> Derivation:
    """Выводит (X → Y) → (¬Y → ¬X)."""
    implication = Impl(left, right)
    not_right = Not(right)
    double_not_left = Not(Not(left))
    d = Derivation([implication, not_right])
    h_implication = d.add_hyp(implication)
    h_not_right = d.add_hyp(not_right)

    a1 = d.add_axiom(
        axiom_a1(not_right, double_not_left),
        "A1: ¬Y → (¬¬X → ¬Y)",
    )
    first_premise = d.add_mp(h_not_right, a1)

    lifted_implication_axiom = d.add_axiom(
        axiom_a1(implication, double_not_left),
        "A1: (X → Y) → (¬¬X → (X → Y))",
    )
    double_not_to_implication = d.add_mp(h_implication, lifted_implication_axiom)

    dne = prove_dne(left)
    dne_map = d.merge(dne)
    double_not_to_left = dne_map[len(dne.steps)]

    a2 = d.add_axiom(
        axiom_a2(double_not_left, left, right),
        "A2: композиция ¬¬X → X и X → Y",
    )
    intermediate = d.add_mp(double_not_to_implication, a2)
    second_premise = d.add_mp(double_not_to_left, intermediate)

    a3 = d.add_axiom(
        axiom_a3(right, Not(left)),
        "A3: из ¬¬X → ¬Y и ¬¬X → Y выводится ¬X",
    )
    intermediate2 = d.add_mp(first_premise, a3)
    d.add_mp(second_premise, intermediate2)

    return d.deduct(not_right).deduct(implication)


@lru_cache(maxsize=None)
def prove_case_elimination(variable: Formula, conclusion: Formula) -> Derivation:
    """Выводит (X→C)→((¬X→C)→C) из A1-A3."""
    pos_imp = Impl(variable, conclusion)
    neg_imp = Impl(Not(variable), conclusion)
    not_conclusion = Not(conclusion)
    d = Derivation([pos_imp, neg_imp])
    h_pos = d.add_hyp(pos_imp)
    h_neg = d.add_hyp(neg_imp)

    contra_pos = prove_contrapositive(variable, conclusion)
    contra_pos_map = d.merge(contra_pos)
    contra_pos_theorem = contra_pos_map[len(contra_pos.steps)]
    not_conclusion_to_not_variable = d.add_mp(h_pos, contra_pos_theorem)

    contra_neg = prove_contrapositive(Not(variable), conclusion)
    contra_neg_map = d.merge(contra_neg)
    contra_neg_theorem = contra_neg_map[len(contra_neg.steps)]
    not_conclusion_to_double_not_variable = d.add_mp(h_neg, contra_neg_theorem)

    dne_variable = prove_dne(variable)
    dne_map = d.merge(dne_variable)
    dne_line = dne_map[len(dne_variable.steps)]
    dne_formula = dne_variable.conclusion

    lift_dne = d.add_axiom(
        axiom_a1(dne_formula, not_conclusion),
        "A1: перенос ¬¬X → X под условие ¬C",
    )
    not_conclusion_to_dne = d.add_mp(dne_line, lift_dne)

    a2 = d.add_axiom(
        axiom_a2(not_conclusion, Not(Not(variable)), variable),
        "A2: получение ¬C → X из ¬C → ¬¬X и ¬¬X → X",
    )
    intermediate = d.add_mp(not_conclusion_to_dne, a2)
    not_conclusion_to_variable = d.add_mp(
        not_conclusion_to_double_not_variable, intermediate
    )

    a3 = d.add_axiom(
        axiom_a3(variable, conclusion),
        "A3: разбор случаев X и ¬X",
    )
    intermediate2 = d.add_mp(not_conclusion_to_not_variable, a3)
    d.add_mp(not_conclusion_to_variable, intermediate2)

    return d.deduct(neg_imp).deduct(pos_imp)


# ---------------------------------------------------------------------------
# Доказательство формулы по таблице истинности и теореме о дедукции
# ---------------------------------------------------------------------------
