import time
import sys
import os
import glob
import csv

sys.setrecursionlimit(2000)

def parse_dimacs(file_path):
    clauses = []
    num_vars = 0
    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()
    
    tokens = []
    for line in text.split('\n'):
        line = line.strip()
        if not line or line.startswith('c') or line.startswith('%'):
            continue
        if line.startswith('p'):
            parts = line.split()
            if len(parts) >= 4 and parts[1] == 'cnf':
                num_vars = int(parts[2])
        else:
            tokens.extend(line.split())
    
    current_clause = []
    for token in tokens:
        try:
            value = int(token)
        except ValueError:
            continue
        if value == 0:
            if current_clause:
                clauses.append(current_clause)
                current_clause = []
        else:
            current_clause.append(value)
    if current_clause:
        clauses.append(current_clause)
    return num_vars, clauses

def solve_brute_force(num_vars, clauses):
    import itertools
    checked_count = 0  # Счётчик проверенных присваиваний
    
    for bits in itertools.product([False, True], repeat=num_vars):
        checked_count += 1
        assignment = {i + 1: bits[i] for i in range(num_vars)}
        
        is_satisfied = True
        for clause in clauses:
            clause_is_true = False
            for lit in clause:
                var = abs(lit)
                if (lit > 0 and assignment[var]) or (lit < 0 and not assignment[var]):
                    clause_is_true = True
                    break
            if not clause_is_true:
                is_satisfied = False
                break
        if is_satisfied:
            return True, assignment, checked_count
            
    return False, None, checked_count

def solve_dpll(num_vars, clauses):
    call_counter = [0]  # Счётчик рекурсивных вызовов
    
    def simplify(current_clauses, assignment):
        new_clauses = []
        for clause in current_clauses:
            is_satisfied = False
            new_clause = []
            for lit in clause:
                var = abs(lit)
                if var in assignment:
                    if (lit > 0) == assignment[var]:
                        is_satisfied = True
                        break
                else:
                    new_clause.append(lit)
            if not is_satisfied:
                new_clauses.append(new_clause)
        return new_clauses

    def unit_propagate(current_clauses, assignment):
        changed = True
        while changed:
            changed = False
            for clause in current_clauses:
                if len(clause) == 1:
                    lit = clause[0]
                    var = abs(lit)
                    if var not in assignment:
                        assignment[var] = (lit > 0)
                        current_clauses = simplify(current_clauses, assignment)
                        changed = True
                        break
            for clause in current_clauses:
                if len(clause) == 0:
                    return False, current_clauses
        return True, current_clauses

    def dpll_recursive(current_clauses, assignment):
        call_counter[0] += 1
        
        current_clauses = simplify(current_clauses, assignment)
        if len(current_clauses) == 0:
            return True, assignment
            
        sat, current_clauses = unit_propagate(current_clauses, assignment)
        if not sat:
            return False, None
        if len(current_clauses) == 0:
            return True, assignment

        unassigned_var = None
        for clause in current_clauses:
            for lit in clause:
                var = abs(lit)
                if var not in assignment:
                    unassigned_var = var
                    break
            if unassigned_var is not None:
                break
                
        if unassigned_var is None:
            return True, assignment

        assignment[unassigned_var] = True
        sat, res = dpll_recursive(current_clauses, assignment.copy())
        if sat:
            return True, res
            
        assignment[unassigned_var] = False
        sat, res = dpll_recursive(current_clauses, assignment.copy())
        if sat:
            return True, res
            
        return False, None

    is_sat, assignment = dpll_recursive(clauses, {})
    return is_sat, assignment, call_counter[0]

def benchmark_suite(variables, base_path="data"):

    all_results = {"SAT": {}, "UNSAT": {}}

    for num_vars in variables:
        print(f"\n{'='*60}")
        print(f"тестирование n = {num_vars}")
        print(f"{'='*60}")

        for task_type in ["SAT", "UNSAT"]:
            folder_name = f"n{num_vars}_{task_type}"
            folder_path = os.path.join(base_path, folder_name)

            if not os.path.exists(folder_path):
                print(f"Папка {folder_path} не найдена, пропускаем")
                continue

            cnf_files = sorted(glob.glob(os.path.join(folder_path, "*.cnf")))
            print(f"\n  Папка: {folder_name} ({len(cnf_files)} файлов)")

            if num_vars not in all_results[task_type]:
                all_results[task_type][num_vars] = []

            for i, file_path in enumerate(cnf_files):
                num_vars_actual, clauses = parse_dimacs(file_path)

                # Brute Force
                start_time = time.perf_counter()
                is_sat_bf, _, bf_ops = solve_brute_force(num_vars_actual, clauses)
                bf_time = time.perf_counter() - start_time

                # DPLL
                start_time = time.perf_counter()
                is_sat_dpll, _, dpll_ops = solve_dpll(num_vars_actual, clauses)
                dpll_time = time.perf_counter() - start_time

                print(f"  [{i+1}/{len(cnf_files)}] {os.path.basename(file_path)} | "
                      f"BF: {bf_ops:>8} ops | DPLL: {dpll_ops:>4} ops | Match: {is_sat_bf == is_sat_dpll}")

                if is_sat_bf != is_sat_dpll:
                    print(f"!ОШИБКА!: результаты не совпадают!")

                all_results[task_type][num_vars].append((bf_time, dpll_time, bf_ops, dpll_ops))

    # Сохраняем ВСЕ индивидуальные замеры
    for task_type in ["SAT", "UNSAT"]:
        filename = os.path.join(base_path, f"{task_type}_results.csv")
        save_results_to_csv(all_results[task_type], filename)

    print("\n" + "="*60)
    print("Бенчмарк завершен! Данные для анализа сохранены в CSV.")
    print("="*60)

def save_results_to_csv(results_by_n, filename):
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        max_files = max(len(v) for v in results_by_n.values()) if results_by_n else 0

        header = ["num_vars"]
        for i in range(max_files):
            header.extend([f"bf_time_{i+1}", f"dpll_time_{i+1}", f"bf_ops_{i+1}", f"dpll_ops_{i+1}"])
        writer.writerow(header)

        for num_vars in sorted(results_by_n.keys()):
            row = [num_vars]
            for bf_time, dpll_time, bf_ops, dpll_ops in results_by_n[num_vars]:
                row.extend([f"{bf_time:.6f}", f"{dpll_time:.6f}", f"{bf_ops}", f"{dpll_ops}"])
            writer.writerow(row)
    print(f"Сохранено: {filename}")

if __name__ == "__main__":
    variables = [10, 13, 15, 17, 20, 22, 25]
    benchmark_suite(variables, base_path="data")