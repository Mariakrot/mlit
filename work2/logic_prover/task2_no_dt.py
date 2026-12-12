from __future__ import annotations

from .formulas import Formula
from .proof_core import Derivation
from .task1_dt import prove_tautology as prove_with_dt
from .dt_elimination import eliminate_all_dt


def prove_tautology(formula: Formula) -> Derivation:
    """Строит доказательство без DT: только A1-A3 и Modus ponens."""
    return eliminate_all_dt(prove_with_dt(formula))
