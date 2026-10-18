"""
QAI Benchmark - Framework de benchmark para comparação QPU vs CPU em otimização combinatória.

Pacotes:
- core: Tipos base, registry, utilitários
- problems: Geradores de problemas (Max-Cut, QUBO, TSP, Portfolio, MIS, MVC, Coloring)
- solvers: Solvers clássicos e quânticos
- reports: Geração de relatórios (HTML, JSON, CSV, Markdown)
- cli: Interface de linha de comando
"""
__version__ = "0.1.0"
__author__ = "QAI Research Team"

# Import core types
from qai_benchmark.core import (
    ProblemType, SolverType, BackendType,
    ProblemInstance, SolverConfig, BenchmarkResult, BenchmarkSuite,
    SolverRegistry, ProblemRegistry
)

# Import solvers to trigger registration
import qai_benchmark.solvers.classical
import qai_benchmark.solvers.quantum

# Import problems to trigger registration
import qai_benchmark.problems

# Import reports
import qai_benchmark.reports

__all__ = [
    "ProblemType", "SolverType", "BackendType",
    "ProblemInstance", "SolverConfig", "BenchmarkResult", "BenchmarkSuite",
    "SolverRegistry", "ProblemRegistry",
    "__version__"
]