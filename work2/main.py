from __future__ import annotations

from typing import Dict

from logic_prover.examples import test_formulas
from logic_prover.formula_utils import eliminate_connectives, parse_formula
from logic_prover.proof_core import Derivation, proof_step_count
from logic_prover.proof_verifier import verify_proof
from logic_prover.task1_dt import prove_tautology as prove_with_dt
from logic_prover.task2_no_dt import prove_tautology as prove_without_dt


def run_tests(use_dt: bool = True, show_proofs: bool = False) -> None:
    mode_name = (
        "с теоремой о дедукции (DT)"
        if use_dt else "без DT (только A1-A3 и MP)"
    )
    print(f"\nтестирование A1-A11: режим {mode_name}")
    prover = prove_with_dt if use_dt else prove_without_dt

    for name, original in test_formulas().items():
        normalized = eliminate_connectives(original)
        print("\n" + "=" * 88)
        print(f"{name}: {original}")
        print(f"После замены связок: {normalized}")

        proof = prover(normalized)
        if not verify_proof(proof, print_steps=False):
            raise RuntimeError(f"Проверка доказательства {name} не пройдена")
        if not use_dt and any(step.reason == "DT" for step in proof.steps):
            raise RuntimeError(f"В доказательстве {name} остались шаги DT")

        print(
            "Число шагов доказательства (включая вложенные подвыводы): "
            f"{proof_step_count(proof)}"
        )
        print("Проверка: доказательство корректно")
        if show_proofs:
            print("Полный вывод:")
            verify_proof(proof, print_steps=True)
        else:
            print("Полный вывод скрыт (отключён флагом печати).")


def main() -> None:
    print("ИСЧИСЛЕНИЕ ВЫСКАЗЫВАНИЙ")
    print("Выберите способ доказательства:")
    print("1 — задание 1: A1-A3, Modus ponens и теорема о дедукции (DT)")
    print("2 — задание 2: раскрытие DT; только A1-A3 и Modus ponens")
    try:
        choice = input("Ваш выбор (1 или 2): ").strip()
    except EOFError:
        return

    if choice not in ("1", "2"):
        print("Неизвестный режим. Выберите 1 или 2.")
        return

    use_dt = choice == "1"
    prover = prove_with_dt if use_dt else prove_without_dt
    if use_dt:
        print("\nРежим задания 1: применения теоремы о дедукции будут показаны явно.")
    else:
        print("\nРежим задания 2: каждое применение DT будет раскрыто через A1-A3 и MP.")

    try:
        print("\nВыводить полные доказательства в терминал?")
        print("1 — да, показывать все шаги и вложенные подвыводы")
        print("0 — нет, показывать только число шагов и результат проверки")
        show_proofs = input("Ваш выбор (1 или 0, по умолчанию 0): ").strip() == "1"
    except EOFError:
        show_proofs = False

    print("Конъюнкция заменяется на ¬(A → ¬B), дизъюнкция — на (¬A → B).")
    try:
        run_tests(use_dt=use_dt, show_proofs=show_proofs)
    except (ValueError, RuntimeError, RecursionError) as error:
        print("Ошибка при тестировании:", error)
        return

    try:
        source = input(
            "\nВведите свою формулу (например, (A → B) → (¬B → ¬A)); "
            "Enter — завершить: "
        ).strip()
    except EOFError:
        return
    if not source:
        return

    try:
        original = parse_formula(source)
        normalized = eliminate_connectives(original)
        print("Исходная формула:", original)
        print("После замены связок:", normalized)
        proof = prover(normalized)
        print(
            "Число шагов доказательства (включая вложенные подвыводы): "
            f"{proof_step_count(proof)}"
        )
        if not verify_proof(proof, print_steps=False):
            raise RuntimeError("Проверка пользовательского доказательства не пройдена")
        print("Проверка: доказательство корректно")
        if show_proofs:
            verify_proof(proof, print_steps=True)
        else:
            print("Полный вывод скрыт (отключён флагом печати).")
    except (ValueError, RecursionError, RuntimeError) as error:
        print("Не удалось построить доказательство:", error)


if __name__ == "__main__":
    main()
