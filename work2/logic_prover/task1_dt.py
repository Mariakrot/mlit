from __future__ import annotations

from .axioms import check_axiom
from .formula_utils import eliminate_connectives, find_counterexample, variables_in
from .formulas import Formula
from .proof_core import Derivation
from .proof_search import ProofSearchFailure, prove_by_cases, prove_from_assumptions
from .proof_verifier import verify_proof


def prove_tautology(formula: Formula) -> Derivation:
    """Строит доказательство тавтологии с явными применениями DT (задание 1)."""
    formula = eliminate_connectives(formula)
    direct_axiom = check_axiom(formula)
    if direct_axiom is not None:
        direct = Derivation()
        direct.add_axiom(formula, f"Формула является экземпляром {direct_axiom}")
        return direct

    counterexample = find_counterexample(formula)
    if counterexample is not None:
        values = ", ".join(
            f"{name}={value}" for name, value in counterexample.items()
        )
        raise ValueError(f"Формула не является тавтологией. Контрпример: {values}")

    try:
        proof = prove_from_assumptions(formula)
        if verify_proof(proof, print_steps=False) and not proof.assumptions:
            return proof
    except (ProofSearchFailure, RecursionError, ValueError):
        pass

    # Резервный универсальный метод: разбор всех оценок с последующим объединением случаев и применением теоремы о дедукции.
    return prove_by_cases(formula, variables_in(formula))
