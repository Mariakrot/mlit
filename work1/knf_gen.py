import os
import random
import sys

sys.setrecursionlimit(2000)


# ==============================================================================
# ПАРСЕР DIMACS CNF
# ==============================================================================
def parse_dimacs(file_path):
    """
    Читает файл в формате DIMACS CNF.
    """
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

def solve_dpll(num_vars, clauses):
    """
    Реализация алгоритма DPLL с Unit Propagation.
    """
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

    return dpll_recursive(clauses, {})

def generate_cnf_to_string(num_vars, num_clauses, k, seed):
    """
    Генерирует CNF в виде строки.
    """
    random.seed(seed)
    
    lines = []
    lines.append(f"c Random {k}-SAT instance")
    lines.append(f"c Variables: {num_vars}, Clauses: {num_clauses}")
    lines.append(f"c Alpha: {num_clauses/num_vars:.2f}")
    lines.append(f"c Seed: {seed}")
    lines.append(f"p cnf {num_vars} {num_clauses}")
    
    for _ in range(num_clauses):
        clause = []
        selected_vars = random.sample(range(1, num_vars + 1), k)
        for var in selected_vars:
            sign = random.choice([-1, 1])
            clause.append(sign * var)
        lines.append(' '.join(map(str, clause)) + ' 0')
    
    return '\n'.join(lines)


def verify_and_generate(target_type, num_vars, num_clauses, k, start_seed, max_attempts=100):
    """
    Генерирует CNF и проверяет его тип через DPLL.
    Повторяет с новым seed, пока не получится
    """
    for attempt in range(max_attempts):
        seed = start_seed + attempt
        
        content = generate_cnf_to_string(num_vars, num_clauses, k, seed)
        
        tmp_file = f"_tmp_verify.cnf"
        with open(tmp_file, 'w') as f:
            f.write(content)
        
        n_vars, clauses = parse_dimacs(tmp_file)
        is_sat, _ = solve_dpll(n_vars, clauses)
        
        os.remove(tmp_file)
        
        if (target_type == "SAT" and is_sat) or (target_type == "UNSAT" and not is_sat):
            return content, seed, attempt + 1
    
    raise RuntimeError(
        f"Не удалось сгенерировать {target_type} инстанс для n={num_vars} "
        f"за {max_attempts} попыток"
    )


def generate_verified_test_suite():
    """
    Создаёт верифицированный тестовый набор.
    """
    k = 3
    num_files_per_type = 10
    var_counts = [10, 13, 15, 17, 20, 22, 25]
    
    alpha_sat = 3.0
    alpha_unsat = 5.0
    
    total_stats = {"SAT": 0, "UNSAT": 0}
    
    for num_vars in var_counts:
        for task_type, alpha in [("SAT", alpha_sat), ("UNSAT", alpha_unsat)]:
            folder_name = f"n{num_vars}_{task_type}"
            folder_path = os.path.join("data", folder_name)
            os.makedirs(folder_path, exist_ok=True)
            
            num_clauses = int(alpha * num_vars)
            base_seed = num_vars * 1000 + (0 if task_type == "SAT" else 500)
            
            print(f"\n{folder_name} (n={num_vars}, m={num_clauses}, α={alpha})")
            
            generated = 0
            file_index = 0
            attempts_sum = 0
            
            while generated < num_files_per_type:
                try:
                    content, used_seed, attempts = verify_and_generate(
                        target_type=task_type,
                        num_vars=num_vars,
                        num_clauses=num_clauses,
                        k=k,
                        start_seed=base_seed + file_index * 100
                    )
                except RuntimeError as e:
                    print(f"   {e}")
                    break
                
                filename = os.path.join(folder_path, f"instance_{generated:02d}.cnf")
                with open(filename, 'w') as f:
                    f.write(content)
                
                attempts_sum += attempts
                generated += 1
                file_index += 1
                
                if attempts > 1:
                    print(f"[{generated}/{num_files_per_type}] "
                          f"seed={used_seed}, попыток={attempts}")
                else:
                    print(f" [{generated}/{num_files_per_type}] "
                          f"seed={used_seed} (с 1-й попытки)")
            
            avg_attempts = attempts_sum / generated if generated > 0 else 0
            print(f" Среднее число попыток на файл: {avg_attempts:.2f}")
            total_stats[task_type] += attempts_sum
    
    print("\n" + "="*60)
    print(" Генерация завершена!")
    print(f" Суммарные попытки: SAT={total_stats['SAT']}, UNSAT={total_stats['UNSAT']}")
    print("="*60)


if __name__ == "__main__":
    generate_verified_test_suite()