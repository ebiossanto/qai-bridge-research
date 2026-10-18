"""
Testes básicos do core do QAI Benchmark.
"""
import sys
sys.path.insert(0, "..")

from qai_benchmark import (
    ProblemType, SolverType, BackendType,
    ProblemInstance, SolverConfig, BenchmarkResult,
    SolverRegistry, ProblemRegistry
)
from qai_benchmark.problems import MaxCutGenerator, QUBOGenerator


def test_problem_generation():
    """Testa geracao de problemas."""
    print("Testando geracao de problemas...")
    
    # Max-Cut
    maxcut_gen = MaxCutGenerator()
    problem = maxcut_gen.generate(size=8, seed=42, density=0.5)
    
    assert problem.problem_type == ProblemType.MAX_CUT
    assert problem.size == 8
    assert problem.seed == 42
    assert "edges" in problem.parameters
    assert "weights" in problem.parameters
    assert "adjacency" in problem.parameters
    
    # Avaliar solução
    solution = [0, 1, 0, 1, 1, 0, 1, 0]
    value = maxcut_gen.evaluate_solution(problem, solution)
    assert isinstance(value, float)
    
    print(f"  [OK] Max-Cut: {len(problem.parameters['edges'])} arestas, valor solucao: {value:.2f}")
    
    # QUBO
    qubo_gen = QUBOGenerator()
    problem = qubo_gen.generate(size=6, seed=123, density=0.3)
    
    assert problem.problem_type == ProblemType.QUBO
    assert problem.size == 6
    assert "Q" in problem.parameters
    
    solution = [1, 0, 1, 0, 1, 0]
    value = qubo_gen.evaluate_solution(problem, solution)
    assert isinstance(value, float)
    
    print(f"  [OK] QUBO: {len(problem.parameters['Q'])} termos, valor solucao: {value:.2f}")


def test_solver_registry():
    """Testa registry de solvers."""
    print("Testando registry de solvers...")
    
    available = SolverRegistry.list_available()
    print(f"  Solvers registrados: {len(available)}")
    
    # Testar criação de solvers clássicos
    for solver_type in [
        SolverType.CLASSICAL_SA,
        SolverType.CLASSICAL_GA,
        SolverType.CLASSICAL_GREEDY,
    ]:
        config = SolverConfig(solver_type=solver_type, max_time_seconds=10.0)
        solver = SolverRegistry.create(config)
        assert solver is not None
        print(f"  [OK] {solver_type.value} criado com sucesso")
    
    # Verificar quânticos (sem dependências instaladas)
    quantum_solvers = [
        SolverType.QAOA_SIMULATOR,
        SolverType.HYBRID_ADAPTIVE,
    ]
    for solver_type in quantum_solvers:
        config = SolverConfig(solver_type=solver_type, max_time_seconds=10.0)
        try:
            solver = SolverRegistry.create(config)
            print(f"  [OK] {solver_type.value} criado (dependencias disponiveis)")
        except Exception as e:
            print(f"  [AVISO] {solver_type.value}: {type(e).__name__} (esperado sem dependencias)")


def test_problem_registry():
    """Testa registry de problemas."""
    print("Testando registry de problemas...")
    
    available = ProblemRegistry.list_available()
    print(f"  Problemas registrados: {len(available)}")
    
    for ptype in [ProblemType.MAX_CUT, ProblemType.QUBO, ProblemType.PORTFOLIO]:
        generator = ProblemRegistry.create(ptype)
        assert generator is not None
        print(f"  [OK] {ptype.value} gerador criado")


def test_data_classes():
    """Testa serialização das classes de dados."""
    print("Testando classes de dados...")
    
    # ProblemInstance
    problem = ProblemInstance(
        problem_type=ProblemType.MAX_CUT,
        size=10,
        seed=42,
        density=0.5,
        parameters={"test": "value"}
    )
    
    d = problem.to_dict()
    assert d["problem_type"] == "max_cut"
    assert d["size"] == 10
    print(f"  [OK] ProblemInstance serializacao OK")
    
    # SolverConfig
    config = SolverConfig(
        solver_type=SolverType.CLASSICAL_SA,
        backend=BackendType.LOCAL_SIMULATOR,
        max_time_seconds=60.0,
        parameters={"temp": 10.0}
    )
    
    d = config.to_dict()
    assert d["solver_type"] == "classical_simulated_annealing"
    print(f"  [OK] SolverConfig serializacao OK")
    
    # BenchmarkResult
    result = BenchmarkResult(
        run_id="test123",
        problem=problem,
        solver=config,
        solution_value=100.0,
        optimal_gap=0.05,
        time_seconds=1.5,
        converged=True
    )
    
    json_str = result.to_json()
    assert "test123" in json_str
    print(f"  [OK] BenchmarkResult serializacao JSON OK")


def run_all_tests():
    """Executa todos os testes."""
    print("=" * 60)
    print("TESTES BASICOS - QAI BENCHMARK")
    print("=" * 60)
    
    test_problem_generation()
    test_solver_registry()
    test_problem_registry()
    test_data_classes()
    
    print("\n" + "=" * 60)
    print("TODOS OS TESTES PASSARAM!")
    print("=" * 60)


if __name__ == "__main__":
    run_all_tests()