"""
CLI principal do QAI Benchmark.
"""
from __future__ import annotations
import argparse
import sys
import os
import time
import json
from typing import List, Optional
from pathlib import Path

# Adicionar path do projeto
sys.path.insert(0, str(Path(__file__).parent.parent))

from qai_benchmark.core import (
    ProblemType, SolverType, BackendType,
    ProblemInstance, SolverConfig, BenchmarkSuite,
    BenchmarkResult, HybridCostParams, HybridRouter,
    SolverRegistry, ProblemRegistry
)
from qai_benchmark.problems import ProblemRegistry as _
from qai_benchmark.solvers import *
from qai_benchmark.reports import (
    export_json, export_csv, export_html, export_markdown
)


# ============================================================
# PRESETS DE CONFIGURAÇÃO
# ============================================================

DEFAULT_SOLVERS = [
    SolverType.CLASSICAL_EXACT_BRUTE,
    SolverType.CLASSICAL_SA,
    SolverType.CLASSICAL_GA,
    SolverType.CLASSICAL_TABU,
    SolverType.CLASSICAL_GREEDY,
    SolverType.CLASSICAL_QAOA_INSPIRED,
    SolverType.QAOA_SIMULATOR,
    SolverType.HYBRID_ADAPTIVE,
]

QUANTUM_SOLVERS = [
    SolverType.QAOA_SIMULATOR,
    SolverType.QAOA_IBM,
    SolverType.QAOA_BRAKET,
    SolverType.QAOA_AZURE,
    SolverType.QAOA_DWAVE,
]

CLASSICAL_SOLVERS = [
    SolverType.CLASSICAL_EXACT_BRUTE,
    SolverType.CLASSICAL_SA,
    SolverType.CLASSICAL_GA,
    SolverType.CLASSICAL_TABU,
    SolverType.CLASSICAL_GREEDY,
    SolverType.CLASSICAL_QAOA_INSPIRED,
]

ALL_SOLVERS = DEFAULT_SOLVERS + QUANTUM_SOLVERS


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def parse_solver_list(solver_names: str) -> List[SolverType]:
    """Converte string de nomes de solvers para lista de SolverType."""
    solvers = []
    for name in solver_names.split(","):
        name = name.strip()
        try:
            solvers.append(SolverType(name))
        except ValueError:
            # Tentar match parcial
            matches = [s for s in SolverType if name.lower() in s.value.lower()]
            if matches:
                solvers.extend(matches)
            else:
                print(f"⚠️  Solver desconhecido: {name}", file=sys.stderr)
    return solvers


def parse_problem_list(problem_names: str) -> List[ProblemType]:
    """Converte string de nomes de problemas para lista de ProblemType."""
    problems = []
    for name in problem_names.split(","):
        name = name.strip()
        try:
            problems.append(ProblemType(name))
        except ValueError:
            matches = [p for p in ProblemType if name.lower() in p.value.lower()]
            if matches:
                problems.extend(matches)
            else:
                print(f"⚠️  Problema desconhecido: {name}", file=sys.stderr)
    return problems


def create_solver_configs(solver_types: List[SolverType], 
                          args) -> List:
    """Cria configurações de solvers a partir de argumentos."""
    configs = []
    
    for solver_type in solver_types:
        config = SolverConfig(
            solver_type=solver_type,
            backend=args.backend,
            max_time_seconds=args.timeout,
            num_threads=args.threads,
            parameters={
                "p_layers": args.p_layers,
                "shots": args.shots,
                "optimizer": args.optimizer,
                "max_iter": args.max_iter,
                "initial_temp": args.initial_temp,
                "cooling_rate": args.cooling_rate,
                "pop_size": args.pop_size,
                "mutation_rate": args.mutation_rate,
                "generations": args.generations,
                "tabu_tenure": args.tabu_tenure,
                "num_reads": args.num_reads,
                "annealing_time": args.annealing_time,
                "use_magic_states": args.magic_states,
            }
        )
        
        # Credenciais para backends quânticos
        if args.ibm_token:
            config.credentials["token"] = args.ibm_token
        if args.aws_key:
            config.credentials["aws_access_key_id"] = args.aws_key
            config.credentials["aws_secret_access_key"] = args.aws_secret
        if args.azure_workspace:
            config.credentials["workspace"] = args.azure_workspace
        if args.dwave_token:
            config.credentials["token"] = args.dwave_token
        
        configs.append(config)
    
    return configs


def create_problems(problem_types: List[ProblemType], args) -> List[ProblemInstance]:
    """Cria instâncias de problemas."""
    problems = []
    
    for ptype in problem_types:
        for size in args.sizes:
            for rep in range(args.repetitions):
                seed = args.seed + rep * 1000 + size * 100
                generator = ProblemRegistry.create(ptype)
                
                problem = generator.generate(
                    size=size,
                    seed=seed,
                    density=args.density,
                    weighted=args.weighted,
                    num_colors=args.num_colors,
                    risk_aversion=args.risk_aversion,
                    budget=args.budget,
                )
                problems.append(problem)
    
    return problems


def run_benchmark(problems: List[ProblemInstance], 
                  solver_configs: List,
                  args) -> List:
    """Executa benchmark completo."""
    results = []
    total = len(problems) * len(solver_configs)
    current = 0
    
    print(f"\n[INICIANDO] Benchmark: {total} execucoes")
    print(f"   Problemas: {len(set((p.problem_type.value, p.size) for p in problems))}")
    print(f"   Solvers: {len(solver_configs)}")
    print(f"   Repetições: {args.repetitions}")
    print(f"   Timeout: {args.timeout}s por execução\n")
    
    for problem in problems:
        for config in solver_configs:
            current += 1
            
            # Pular combinações inválidas
            if config.solver_type == SolverType.CLASSICAL_EXACT_BRUTE and problem.size > 20:
                continue
            if config.solver_type == SolverType.CLASSICAL_EXACT_MILP and problem.problem_type not in [
                ProblemType.QUBO, ProblemType.MAX_CUT, ProblemType.PORTFOLIO
            ]:
                continue
            if config.solver_type == SolverType.QAOA_DWAVE and problem.problem_type not in [
                ProblemType.QUBO, ProblemType.PORTFOLIO
            ]:
                continue
            
            try:
                solver = SolverRegistry.create(config)
                
                # Progresso
                pct = (current / total) * 100
                bar_len = 30
                filled = int(bar_len * current / total)
                bar = "#" * filled + "-" * (bar_len - filled)
                
                print(f"\r[{bar}] {pct:5.1f}% | {problem.problem_type.value} n={problem.size} | {config.solver_type.value}", end="", flush=True)
                
                result = solver.solve(problem)
                results.append(result)
                
            except Exception as e:
                print(f"\n[ERRO] Erro em {config.solver_type.value} / {problem.problem_type.value} n={problem.size}: {e}")
                # Criar resultado de erro
                error_result = BenchmarkResult(
                    run_id="err",
                    problem=problem,
                    solver=config,
                    solution_value=float("inf"),
                    optimal_gap=1.0,
                    time_seconds=0,
                    converged=False,
                    error_message=str(e),
                    timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
                )
                results.append(error_result)
    
    print("\n\n[OK] Benchmark concluido!")
    return results


def print_summary(results: List):
    """Imprime resumo dos resultados."""
    if not results:
        print("[ERRO] Nenhum resultado valido")
        return
    
    from collections import defaultdict
    
    solver_stats = defaultdict(lambda: {"gaps": [], "times": [], "costs": [], "count": 0})
    
    for r in results:
        if r.error_message:
            continue
        solver_name = r.solver.solver_type.value
        solver_stats[solver_name]["gaps"].append(r.optimal_gap)
        solver_stats[solver_name]["times"].append(r.time_seconds)
        solver_stats[solver_name]["costs"].append(r.cost_usd)
        solver_stats[solver_name]["count"] += 1
    
    print("\n" + "=" * 80)
    print("[RESUMO] DOS RESULTADOS")
    print("=" * 80)
    print(f"{'Solver':<35} {'Runs':>5} {'Gap Médio':>10} {'Tempo (s)':>10} {'Custo (USD)':>12}")
    print("-" * 80)
    
    for solver_name, stats in sorted(solver_stats.items()):
        if stats["count"] == 0:
            continue
        avg_gap = sum(stats["gaps"]) / stats["count"]
        avg_time = sum(stats["times"]) / stats["count"]
        avg_cost = sum(stats["costs"]) / stats["count"]
        print(f"{solver_name:<35} {stats['count']:>5} {avg_gap:>9.2%} {avg_time:>9.3f} ${avg_cost:>11.6f}")
    
    # Melhor solver por gap
    valid = [(s, sum(stats["gaps"])/stats["count"]) 
             for s, stats in solver_stats.items() if stats["count"] > 0]
    if valid:
        best = min(valid, key=lambda x: x[1])
        print(f"\n[MELHOR] Melhor solver (menor gap): {best[0]} ({best[1]:.2%})")


# ============================================================
# COMANDOS CLI
# ============================================================

def cmd_run(args):
    """Comando principal: executar benchmark."""
    
    # Parse solvers e problemas
    solvers = parse_solver_list(args.solvers) if args.solvers else DEFAULT_SOLVERS
    problems = parse_problem_list(args.problems) if args.problems else [ProblemType.MAX_CUT]
    
    # Validação
    if not solvers:
        print("[ERRO] Nenhum solver valido especificado")
        return 1
    if not problems:
        print("[ERRO] Nenhum problema valido especificado")
        return 1
    
    # Criar configs
    solver_configs = create_solver_configs(solvers, args)
    problem_instances = create_problems(problems, args)
    
    # Executar
    results = run_benchmark(problem_instances, solver_configs, args)
    
    # Resumo
    print_summary(results)
    
    # Exportar
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    
    if args.format in ["json", "all"]:
        json_path = output_dir / f"benchmark_{timestamp}.json"
        export_json(results, str(json_path))
        print(f"[JSON] salvo em: {json_path}")
    
    if args.format in ["csv", "all"]:
        csv_path = output_dir / f"benchmark_{timestamp}.csv"
        export_csv(results, str(csv_path))
        print(f"[CSV] salvo em: {csv_path}")
    
    if args.format in ["html", "all"]:
        html_path = output_dir / f"benchmark_{timestamp}.html"
        export_html(results, str(html_path), suite_name=f"QAI Benchmark {timestamp}")
        print(f"[HTML] salvo em: {html_path}")
    
    if args.format in ["md", "markdown", "all"]:
        md_path = output_dir / f"benchmark_{timestamp}.md"
        export_markdown(results, str(md_path), suite_name=f"QAI Benchmark {timestamp}")
        print(f"[MD] salvo em: {md_path}")
    
    return 0


def cmd_list(args):
    """Lista solvers e problemas disponíveis."""
    print("[LISTA] SOLVERS DISPONIVEIS:")
    print("-" * 50)
    
    for s in SolverType:
        # Verificar se está registrado
        if SolverRegistry.get(s):
            status = "[OK]"
        else:
            status = "[NAO IMPLEMENTADO]"
        print(f"  {s.value:<35} {status}")
    
    print("\n[LISTA] PROBLEMAS DISPONIVEIS:")
    print("-" * 50)
    
    for p in ProblemType:
        if ProblemRegistry.get(p):
            status = "[OK]"
        else:
            status = "[NAO IMPLEMENTADO]"
        print(f"  {p.value:<30} {status}")
    
    print("\n[DICA] Use --solvers e --problems para selecionar (separados por vírgula)")
    print("   Ex: --solvers classical_sa,classical_ga,qaoa_simulator")
    print("   Ex: --problems max_cut,qubo,portfolio --sizes 10,15,20")


def cmd_quick(args):
    """Benchmark rápido com configurações padrão."""
    
    # Configuração rápida
    quick_solvers = [
        SolverType.CLASSICAL_SA,
        SolverType.CLASSICAL_GA,
        SolverType.QAOA_SIMULATOR,
        SolverType.HYBRID_ADAPTIVE,
    ]
    
    quick_problems = [ProblemType.MAX_CUT]
    quick_sizes = [8, 10, 12, 14, 16]
    
    # Set all required args
    args.solvers = ",".join(s.value for s in quick_solvers)
    args.problems = ",".join(p.value for p in quick_problems)
    args.sizes = quick_sizes
    args.repetitions = 2
    args.timeout = 60
    args.format = "html"
    args.backend = "local_simulator"
    args.threads = 4
    args.p_layers = 3
    args.shots = 10000
    args.optimizer = "COBYLA"
    args.max_iter = 200
    args.magic_states = False
    args.initial_temp = 10.0
    args.cooling_rate = 0.995
    args.pop_size = 100
    args.mutation_rate = 0.1
    args.generations = 200
    args.tabu_tenure = 10
    args.num_reads = 1000
    args.annealing_time = 20
    args.seed = 42
    args.density = 0.5
    args.weighted = True
    args.num_colors = 3
    args.risk_aversion = 1.0
    args.budget = None
    args.p_layers = 3
    # Credenciais (vazias para modo local)
    args.ibm_token = None
    args.aws_key = None
    args.aws_secret = None
    args.azure_workspace = None
    args.dwave_token = None
    args.output = "./results"  # Diretório de saída padrão
    
    print("[RAPIDO] Modo RAPIDO ativado")
    print(f"   Solvers: {[s.value for s in quick_solvers]}")
    print(f"   Problemas: {[p.value for p in quick_problems]}")
    print(f"   Tamanhos: {quick_sizes}")
    print(f"   Repetições: 2")
    print(f"   Timeout: 60s\n")
    
    return cmd_run(args)


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        prog="qai-benchmark",
        description="QAI Benchmark - Comparação QPU vs CPU para QAOA e otimização combinatória",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  %(prog)s run --solvers classical_sa,classical_ga,qaoa_simulator \\
               --problems max_cut,qubo --sizes 10,15,20 --repetitions 3
  
  %(prog)s quick  # Benchmark rápido com configurações padrão
  
  %(prog)s list  # Lista todos os solvers e problemas disponíveis
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Comandos disponíveis")
    
    # COMANDO: run
    run_parser = subparsers.add_parser("run", help="Executar benchmark completo")
    
    run_parser.add_argument("--solvers", type=str, 
                           help="Lista de solvers (separados por vírgula). Ex: classical_sa,classical_ga,qaoa_simulator")
    run_parser.add_argument("--problems", type=str, default="max_cut",
                           help="Lista de problemas (separados por vírgula). Ex: max_cut,qubo,portfolio")
    run_parser.add_argument("--sizes", type=lambda s: [int(x) for x in s.split(",")], 
                           default=[8, 10, 12, 14, 16, 18, 20],
                           help="Tamanhos dos problemas (separados por vírgula)")
    run_parser.add_argument("--repetitions", "-r", type=int, default=3,
                           help="Repetições por configuração")
    run_parser.add_argument("--timeout", "-t", type=float, default=300.0,
                           help="Timeout por execução (segundos)")
    run_parser.add_argument("--output", "-o", type=str, default="./results",
                           help="Diretório de saída")
    run_parser.add_argument("--format", "-f", choices=["json", "csv", "html", "md", "all"], 
                           default="all", help="Formato de saída")
    run_parser.add_argument("--seed", type=int, default=42,
                           help="Seed para reprodutibilidade")
    
    # Parâmetros dos solvers
    run_parser.add_argument("--backend", type=str, default="local_simulator",
                           choices=[b.value for b in BackendType],
                           help="Backend de execução")
    run_parser.add_argument("--threads", type=int, default=4,
                           help="Número de threads")
    
    # Parâmetros QAOA
    run_parser.add_argument("--p-layers", type=int, default=3,
                           help="Camadas QAOA (p)")
    run_parser.add_argument("--shots", type=int, default=10000,
                           help="Número de shots (medições)")
    run_parser.add_argument("--optimizer", type=str, default="COBYLA",
                           help="Otimizador clássico (COBYLA, SLSQP, etc.)")
    run_parser.add_argument("--max-iter", type=int, default=200,
                           help="Iterações máximas do otimizador")
    run_parser.add_argument("--magic-states", action="store_true",
                           help="Usar estados mágicos cultivados (H2)")
    
    # Parâmetros Simulated Annealing
    run_parser.add_argument("--initial-temp", type=float, default=10.0)
    run_parser.add_argument("--cooling-rate", type=float, default=0.995)
    
    # Parâmetros Genetic Algorithm
    run_parser.add_argument("--pop-size", type=int, default=100)
    run_parser.add_argument("--mutation-rate", type=float, default=0.1)
    run_parser.add_argument("--generations", type=int, default=200)
    
    # Parâmetros Tabu Search
    run_parser.add_argument("--tabu-tenure", type=int, default=10)
    
    # Parâmetros D-Wave
    run_parser.add_argument("--num-reads", type=int, default=1000)
    run_parser.add_argument("--annealing-time", type=int, default=20)
    
    # Credenciais
    run_parser.add_argument("--ibm-token", type=str, help="Token IBM Quantum")
    run_parser.add_argument("--aws-key", type=str, help="AWS Access Key")
    run_parser.add_argument("--aws-secret", type=str, help="AWS Secret Key")
    run_parser.add_argument("--azure-workspace", type=str, help="Azure Quantum Workspace")
    run_parser.add_argument("--dwave-token", type=str, help="D-Wave Token")
    
    # COMANDO: quick
    subparsers.add_parser("quick", help="Benchmark rápido com configurações padrão")
    
    # COMANDO: list
    subparsers.add_parser("list", help="Lista solvers e problemas disponíveis")
    
    # Parse
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    if args.command == "run":
        return cmd_run(args)
    elif args.command == "quick":
        return cmd_quick(args)
    elif args.command == "list":
        cmd_list(args)
        return 0
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())