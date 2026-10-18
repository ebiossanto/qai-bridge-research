"""
Solvers package - importa todos os solvers registrados.
"""
from qai_benchmark.solvers.classical import *
from qai_benchmark.solvers.quantum import *

__all__ = [
    # Clássicos
    "BruteForceSolver", "SimulatedAnnealingSolver", "GeneticAlgorithmSolver",
    "TabuSearchSolver", "GreedySolver", "MILPSolver", "QAOAInspiredClassicalSolver",
    # Quânticos
    "QAOASimulatorSolver", "QAOAIBMSolver", "QAOABraketSolver",
    "QAOAAzureSolver", "QAOADWaveSolver", "HybridQAOAWarmStartSolver",
    "HybridAdaptiveSolver"
]