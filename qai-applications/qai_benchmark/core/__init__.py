"""
QAI Benchmark - Configuração central e tipos de dados base.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from abc import ABC, abstractmethod
import json
import time
import uuid
from pathlib import Path


class ProblemType(Enum):
    """Tipos de problemas de otimização suportados."""
    MAX_CUT = "max_cut"
    TSP = "tsp"
    QUBO = "qubo"
    PORTFOLIO = "portfolio"
    MIS = "max_independent_set"
    MIN_VERTEX_COVER = "min_vertex_cover"
    GRAPH_COLORING = "graph_coloring"


class SolverType(Enum):
    """Tipos de solvers disponíveis."""
    # Clássicos exatos
    CLASSICAL_EXACT_BRUTE = "classical_exact_brute"
    CLASSICAL_EXACT_BRANCH_BOUND = "classical_exact_branch_bound"
    CLASSICAL_EXACT_MILP = "classical_exact_milp"  # Gurobi/COPT/CBC
    
    # Clássicos heurísticos
    CLASSICAL_SA = "classical_simulated_annealing"
    CLASSICAL_GA = "classical_genetic_algorithm"
    CLASSICAL_TABU = "classical_tabu_search"
    CLASSICAL_GREEDY = "classical_greedy"
    CLASSICAL_QAOA_INSPIRED = "classical_qaoa_inspired"  # Tensor network
    
    # Quânticos
    QAOA_SIMULATOR = "qaoa_simulator"
    QAOA_IBM = "qaoa_ibm"
    QAOA_BRAKET = "qaoa_braket"
    QAOA_AZURE = "qaoa_azure"
    QAOA_DWAVE = "qaoa_dwave"
    VQE_SIMULATOR = "vqe_simulator"
    
    # Híbridos
    HYBRID_QAOA_WARMSTART = "hybrid_qaoa_warmstart"
    HYBRID_ADAPTIVE = "hybrid_adaptive"


class BackendType(Enum):
    """Tipos de backend de execução."""
    LOCAL_SIMULATOR = "local_simulator"
    IBM_QUANTUM = "ibm_quantum"
    AWS_BRAKET = "aws_braket"
    AZURE_QUANTUM = "azure_quantum"
    DWAVE_LEAP = "dwave_leap"
    LOCAL_CPU = "local_cpu"


@dataclass
class ProblemInstance:
    """Instância de problema para benchmark."""
    problem_type: ProblemType
    size: int  # n: número de variáveis/nós
    seed: int = 42
    density: float = 0.5  # Para grafos
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # Metadados
    instance_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    optimal_value: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "problem_type": self.problem_type.value,
            "size": self.size,
            "seed": self.seed,
            "density": self.density,
            "parameters": self.parameters,
            "instance_id": self.instance_id,
            "optimal_value": self.optimal_value,
            "metadata": self.metadata
        }


@dataclass
class SolverConfig:
    """Configuração de um solver."""
    solver_type: SolverType
    backend: BackendType = BackendType.LOCAL_SIMULATOR
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # Credenciais (não serializadas em logs)
    credentials: Dict[str, str] = field(default_factory=dict)
    
    # Recursos
    max_time_seconds: float = 300.0
    max_memory_gb: float = 8.0
    num_threads: int = 4
    
    def to_dict(self) -> Dict:
        return {
            "solver_type": self.solver_type.value,
            "backend": self.backend.value,
            "parameters": self.parameters,
            "max_time_seconds": self.max_time_seconds,
            "max_memory_gb": self.max_memory_gb,
            "num_threads": self.num_threads
        }


@dataclass
class BenchmarkResult:
    """Resultado de uma execução de benchmark."""
    run_id: str
    problem: ProblemInstance
    solver: SolverConfig
    
    # Métricas principais
    solution_value: float
    optimal_gap: float  # (value - optimal) / |optimal|
    time_seconds: float
    
    # Detalhes de execução
    iterations: int = 0
    function_evaluations: int = 0
    converged: bool = False
    convergence_history: List[float] = field(default_factory=list)
    
    # Recursos utilizados
    cpu_time_seconds: float = 0.0
    qpu_time_seconds: float = 0.0
    qpu_shots: int = 0
    peak_memory_mb: float = 0.0
    
    # Qualidade
    fidelity: float = 1.0
    error_rate: float = 0.0
    constraint_violations: int = 0
    
    # Custos
    cost_usd: float = 0.0
    carbon_footprint_kg_co2: float = 0.0
    
    # Metadados
    timestamp: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    hostname: str = ""
    git_commit: str = ""
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "run_id": self.run_id,
            "problem": self.problem.to_dict(),
            "solver": self.solver.to_dict(),
            "solution_value": self.solution_value,
            "optimal_gap": self.optimal_gap,
            "time_seconds": self.time_seconds,
            "iterations": self.iterations,
            "function_evaluations": self.function_evaluations,
            "converged": self.converged,
            "convergence_history": self.convergence_history,
            "cpu_time_seconds": self.cpu_time_seconds,
            "qpu_time_seconds": self.qpu_time_seconds,
            "qpu_shots": self.qpu_shots,
            "peak_memory_mb": self.peak_memory_mb,
            "fidelity": self.fidelity,
            "error_rate": self.error_rate,
            "constraint_violations": self.constraint_violations,
            "cost_usd": self.cost_usd,
            "carbon_footprint_kg_co2": self.carbon_footprint_kg_co2,
            "timestamp": self.timestamp,
            "hostname": self.hostname,
            "git_commit": self.git_commit,
            "error_message": self.error_message
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


@dataclass
class BenchmarkSuite:
    """Suíte completa de benchmark."""
    suite_id: str
    name: str
    description: str
    problems: List[ProblemInstance]
    solvers: List[SolverConfig]
    repetitions: int = 1
    results: List[BenchmarkResult] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    completed_at: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "suite_id": self.suite_id,
            "name": self.name,
            "description": self.description,
            "problems": [p.to_dict() for p in self.problems],
            "solvers": [s.to_dict() for s in self.solvers],
            "repetitions": self.repetitions,
            "results": [r.to_dict() for r in self.results],
            "created_at": self.created_at,
            "completed_at": self.completed_at
        }


# ============================================================
# INTERFACES BASE
# ============================================================

class BaseSolver(ABC):
    """Classe base para todos os solvers."""
    
    def __init__(self, config: SolverConfig):
        self.config = config
        self.stats = {
            "iterations": 0,
            "function_evaluations": 0,
            "cpu_time": 0.0,
            "qpu_time": 0.0,
            "qpu_shots": 0,
            "peak_memory_mb": 0.0
        }
    
    @abstractmethod
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        """Resolve o problema e retorna resultado."""
        pass
    
    def _create_result(self, problem: ProblemInstance, solution_value: float, 
                       optimal_value: Optional[float], time_seconds: float,
                       converged: bool = True, 
                       convergence_history: Optional[List[float]] = None,
                       error_message: Optional[str] = None) -> BenchmarkResult:
        """Cria resultado padronizado."""
        optimal_gap = 0.0
        if optimal_value is not None and optimal_value != 0:
            optimal_gap = abs((solution_value - optimal_value) / optimal_value)
        
        return BenchmarkResult(
            run_id=str(uuid.uuid4())[:8],
            problem=problem,
            solver=self.config,
            solution_value=solution_value,
            optimal_gap=optimal_gap,
            time_seconds=time_seconds,
            iterations=self.stats["iterations"],
            function_evaluations=self.stats["function_evaluations"],
            converged=converged,
            convergence_history=convergence_history or [],
            cpu_time_seconds=self.stats["cpu_time"],
            qpu_time_seconds=self.stats["qpu_time"],
            qpu_shots=self.stats["qpu_shots"],
            peak_memory_mb=self.stats["peak_memory_mb"],
            fidelity=self.stats.get("fidelity", 1.0),
            error_rate=self.stats.get("error_rate", 0.0),
            error_message=error_message
        )
    
    def reset_stats(self):
        self.stats = {k: 0 for k in self.stats}


class BaseProblemGenerator(ABC):
    """Classe base para geradores de problemas."""
    
    @abstractmethod
    def generate(self, size: int, seed: int, **kwargs) -> ProblemInstance:
        """Gera instância de problema."""
        pass
    
    @abstractmethod
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        """Retorna valor ótimo conhecido (se disponível)."""
        pass
    
    @abstractmethod
    def evaluate_solution(self, problem: ProblemInstance, solution: Any) -> float:
        """Avalia qualidade de uma solução."""
        pass


# ============================================================
# UTILITÁRIOS
# ============================================================

def get_git_commit() -> str:
    """Obtém hash do commit atual."""
    try:
        import subprocess
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5
        )
        return result.stdout.strip()
    except:
        return "unknown"


def get_hostname() -> str:
    """Obtém nome do host."""
    import socket
    return socket.gethostname()


def estimate_carbon_footprint(cpu_time: float, qpu_time: float, 
                              cpu_power_watts: float = 65.0,
                              qpu_power_watts: float = 15000.0) -> float:
    """Estima pegada de carbono em kg CO2."""
    # Conversão: kWh * 0.475 kg CO2/kWh (média global)
    cpu_kwh = (cpu_power_watts * cpu_time) / 3_600_000
    qpu_kwh = (qpu_power_watts * qpu_time) / 3_600_000
    return (cpu_kwh + qpu_kwh) * 0.475


# ============================================================
# REGISTRY DE SOLVERS E PROBLEMAS
# ============================================================

class SolverRegistry:
    """Registry de solvers disponíveis."""
    
    _solvers: Dict[SolverType, type] = {}
    
    @classmethod
    def register(cls, solver_type: SolverType):
        def decorator(solver_class: type):
            cls._solvers[solver_type] = solver_class
            return solver_class
        return decorator
    
    @classmethod
    def get(cls, solver_type: SolverType) -> Optional[type]:
        return cls._solvers.get(solver_type)
    
    @classmethod
    def list_available(cls) -> List[SolverType]:
        return list(cls._solvers.keys())
    
    @classmethod
    def create(cls, config: SolverConfig) -> BaseSolver:
        solver_class = cls.get(config.solver_type)
        if solver_class is None:
            raise ValueError(f"Solver {config.solver_type} not registered")
        return solver_class(config)


class ProblemRegistry:
    """Registry de geradores de problemas."""
    
    _generators: Dict[ProblemType, type] = {}
    
    @classmethod
    def register(cls, problem_type: ProblemType):
        def decorator(generator_class: type):
            cls._generators[problem_type] = generator_class
            return generator_class
        return decorator
    
    @classmethod
    def get(cls, problem_type: ProblemType) -> Optional[type]:
        return cls._generators.get(problem_type)
    
    @classmethod
    def list_available(cls) -> List[ProblemType]:
        return list(cls._generators.keys())
    
    @classmethod
    def create(cls, problem_type: ProblemType) -> BaseProblemGenerator:
        generator_class = cls.get(problem_type)
        if generator_class is None:
            raise ValueError(f"Problem generator {problem_type} not registered")
        return generator_class()


# ============================================================
# HYBRID COST PARAMS & ROUTER (H3)
# ============================================================

@dataclass
class HybridCostParams:
    """Parametros da funcao de custo hibrida C = alpha*T_c + beta*T_q + gamma*E."""
    alpha: float = 1.0
    beta: float = 1.0
    gamma: float = 1000.0
    
    def cost(self, result: BenchmarkResult) -> float:
        if result.time_seconds == float('inf'):
            return float('inf')
        return (self.alpha * result.time_seconds + 
                self.beta * result.qpu_time_seconds + 
                self.gamma * result.optimal_gap +
                result.cost_usd * 0.001)


class HybridRouter:
    """Roteador hibrido adaptativo (H3)."""
    
    def __init__(self, params: HybridCostParams):
        self.params = params
    
    def route_and_solve(self, problem: ProblemInstance, solver_configs: List) -> Tuple[Optional[BenchmarkResult], Dict]:
        best_result = None
        best_cost = float("inf")
        
        for config in solver_configs:
            try:
                solver = SolverRegistry.create(config)
                result = solver.solve(problem)
                if result.time_seconds != float('inf'):
                    cost = self.params.cost(result)
                    if cost < best_cost:
                        best_cost = cost
                        best_result = result
            except Exception:
                continue
        
        if best_result is None:
            return None, {}
        
        decision = {
            'chosen': best_result.solver.solver_type.value,
            'cost': best_cost,
            'gap': best_result.optimal_gap,
            'time': best_result.time_seconds
        }
        return best_result, decision
    
    def find_optimal_params(self, problem_sizes: List[int], n_trials: int = 20) -> HybridCostParams:
        best_params = self.params
        best_score = float('inf')
        
        alphas = [0.5, 1.0, 2.0, 5.0]
        betas = [0.5, 1.0, 2.0, 5.0, 10.0]
        gammas = [100, 500, 1000, 2000, 5000]
        
        for alpha in alphas:
            for beta in betas:
                for gamma in gammas:
                    test_params = HybridCostParams(alpha=alpha, beta=beta, gamma=gamma)
                    router = HybridRouter(test_params)
                    
                    total_cost = 0
                    total_gap = 0
                    valid_count = 0
                    
                    for n in problem_sizes:
                        for trial in range(n_trials // len(problem_sizes) + 1):
                            from qai_benchmark.problems import ProblemRegistry, ProblemType
                            problem = ProblemRegistry.create(ProblemType.MAX_CUT).generate(n, seed=trial*100+n)
                            result, _ = router.route_and_solve(problem, [
                                SolverConfig(solver_type=SolverType.CLASSICAL_SA),
                                SolverConfig(solver_type=SolverType.CLASSICAL_GA),
                                SolverConfig(solver_type=SolverType.QAOA_SIMULATOR),
                            ])
                            if result and result.time_seconds != float('inf'):
                                total_cost += test_params.cost(result)
                                total_gap += result.optimal_gap
                                valid_count += 1
                    
                    if valid_count > 0:
                        avg_cost = total_cost / valid_count
                        avg_gap = total_gap / valid_count
                        penalty = 1.0 + max(0, avg_gap - 0.05) * 100
                        score = avg_cost * penalty
                        
                        if score < best_score:
                            best_score = score
                            best_params = test_params
        
        return best_params


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "ProblemType", "SolverType", "BackendType",
    "ProblemInstance", "SolverConfig", "BenchmarkResult", "BenchmarkSuite",
    "BaseSolver", "BaseProblemGenerator",
    "SolverRegistry", "ProblemRegistry",
    "HybridCostParams", "HybridRouter",
    "get_git_commit", "get_hostname", "estimate_carbon_footprint"
]