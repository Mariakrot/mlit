import os
import csv
import numpy as np
import matplotlib.pyplot as plt

def load_results(filename):
    results = {}
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        header = next(reader)
        num_measurements = (len(header) - 1) // 4
        
        for row in reader:
            num_vars = int(row[0])
            bf_ops, dpll_ops = [], []
            for i in range(num_measurements):
                base_idx = 1 + i * 4
                bf_ops.append(int(row[base_idx + 2]))
                dpll_ops.append(int(row[base_idx + 3]))
            
            results[num_vars] = {
                'bf_ops': bf_ops,
                'dpll_ops': dpll_ops,
                'bf_ops_mean': np.mean(bf_ops),
                'dpll_ops_mean': np.mean(dpll_ops)
            }
    return results

def analyze_complexity(results, task_type):
    """Рассчитывает эмпирическую сложность алгоритмов и выводит таблицу"""
    sorted_n = sorted(results.keys())
    x = np.array(sorted_n)
    bf_means = np.array([results[n]['bf_ops_mean'] for n in sorted_n])
    dpll_means = np.array([results[n]['dpll_ops_mean'] for n in sorted_n])
    
    # Эмпирическая оценка сложности
    bf_log_ops = np.log2(bf_means)
    slope_bf, intercept_bf = np.polyfit(x, bf_log_ops, 1)
    
    # Для DPLL оценим аналогично
    dpll_log_ops = np.log2(dpll_means + 1) # +1 чтобы избежать log2(0)
    slope_dpll, intercept_dpll = np.polyfit(x, dpll_log_ops, 1)
    
    # Формируем и выводим красивую таблицу результатов
    print(f"\n{'='*85}")
    print(f" СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ ({task_type} задачи)")
    print(f"{'='*85}")
    print(f"{' N ':<5} | {'Среднее ускорение':<20} | {'Среднее операций BF':<22} | {'Среднее операций DPLL':<22}")
    print(f"{'-'*5}-+-{'-'*20}-+-{'-'*22}-+-{'-'*22}")
    
    for n in sorted_n:
        avg_speedup = results[n]['bf_ops_mean'] / results[n]['dpll_ops_mean'] if results[n]['dpll_ops_mean'] > 0 else 0.0
        print(f" {n:<4} | {avg_speedup:<20.2f}x | {results[n]['bf_ops_mean']:<22.2f} | {results[n]['dpll_ops_mean']:<22.2f}")
    
    print(f"{'='*85}")
    print(f" Эмпирическая сложность Brute Force:  O(2^({slope_bf:.2f} * N))")
    print(f" Эмпирическая сложность DPLL:         O(2^({slope_dpll:.2f} * N))")
    
    if slope_dpll < 0.5:
        print(f" Вывод: На данных задачах DPLL демонстрирует субэкспоненциальное или полиномиальное поведение.")
    else:
        print(f" Вывод: DPLL всё еще имеет экспоненциальную компоненту, но со значительно меньшим основанием степени.")
    print(f"{'='*85}\n")
    
    return x, bf_means, dpll_means, slope_bf, slope_dpll

def plot_analysis(x, bf_means, dpll_means, task_type, output_dir="data"):
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    speedup = bf_means / dpll_means
    
    ax1.plot(x, speedup, marker='o', color='#2E86C1', linewidth=2.5, markersize=8, label='Ускорение (Speedup)')
    ax1.fill_between(x, speedup, color='#2E86C1', alpha=0.15)
    
    ax1.set_xlabel('Количество переменных (N)', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Ускорение (Ops_BF / Ops_DPLL)', fontsize=12, fontweight='bold')
    ax1.set_title(f'Ускорение DPLL относительно Brute Force\n({task_type} задачи)', fontsize=14, fontweight='bold', pad=15)
    ax1.grid(True, linestyle='--', alpha=0.7)
    ax1.tick_params(axis='both', which='major', labelsize=11)

    ax2.plot(x, bf_means, marker='s', color='#E74C3C', linewidth=2.5, markersize=8, label='Brute Force')
    ax2.plot(x, dpll_means, marker='^', color='#27AE60', linewidth=2.5, markersize=8, label='DPLL')
    
    ax2.set_yscale('log')
    ax2.set_xlabel('Количество переменных (N)', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Количество операций (log scale)', fontsize=12, fontweight='bold')
    ax2.set_title(f'Алгоритмическая сложность: операции от N\n({task_type} задачи)', fontsize=14, fontweight='bold', pad=15)
    ax2.grid(True, linestyle='--', alpha=0.7, which="both")
    ax2.legend(fontsize=12, loc='upper left')
    ax2.tick_params(axis='both', which='major', labelsize=11)

    plt.tight_layout()
    
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f"{task_type}_analysis.png")
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    print(f" ✓ График сохранён: {output_path}")
    plt.close()

def main():
    base_path = "data"
    for task_type in ["SAT", "UNSAT"]:
        csv_path = os.path.join(base_path, f"{task_type}_results.csv")
        if not os.path.exists(csv_path):
            print(f"⚠ Файл {csv_path} не найден. Пропуск.")
            continue
        
        print(f"\n▶ Обработка {task_type} данных...")
        results = load_results(csv_path)
        x, bf_means, dpll_means, slope_bf, slope_dpll = analyze_complexity(results, task_type)
        plot_analysis(x, bf_means, dpll_means, task_type, output_dir=base_path)

if __name__ == "__main__":
    main()