"""
Solvers clássicos para benchmark.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
import random
import math
import time
import numpy as np
from qai_benchmark.core import (
    BaseSolver, SolverConfig, ProblemInstance, BenchmarkResult,
    SolverRegistry, SolverType, ProblemType
)


# ============================================================
# SOLVER EXATO POR FORÇA BRUTA (para n pequeno)
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_EXACT_BRUTE)
class BruteForceSolver(BaseSolver):
    """Força bruta exata para problemas pequenos (n <= 20)."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        n = problem.size
        if n > 20:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Tamanho {n} > 20 para força bruta"
            )
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        best_value = float("inf")
        best_solution = None
        history = []
        
        total_combinations = 1 << n
        for mask in range(total_combinations):
            self.stats["iterations"] += 1
            self.stats["function_evaluations"] += 1
            
            solution = [(mask >> i) & 1 for i in range(n)]
            value = generator.evaluate_solution(problem, solution)
            
            if value < best_value:
                best_value = value
                best_solution = solution
                history.append(best_value)
            
            # Early exit se tempo esgotado
            if time.perf_counter() - start_time > self.config.max_time_seconds:
                break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, best_value, optimal, elapsed,
            converged=(best_solution is not None),
            convergence_history=history
        )
    
    def _get_generator(self, problem_type: ProblemType):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# SIMULATED ANNEALING
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_SA)
class SimulatedAnnealingSolver(BaseSolver):
    """Simulated Annealing para otimização combinatória."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        # Parâmetros
        params = self.config.parameters
        initial_temp = params.get("initial_temp", 10.0)
        cooling_rate = params.get("cooling_rate", 0.995)
        min_temp = params.get("min_temp", 1e-6)
        iterations_per_temp = params.get("iterations_per_temp", 100)
        restart_count = params.get("restart_count", 3)
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        n = problem.size
        best_overall = float("inf")
        best_solution_overall = None
        history = []
        
        for restart in range(restart_count):
            # Solução inicial aleatória
            current = [random.randint(0, 1) for _ in range(n)]
            current_value = generator.evaluate_solution(problem, current)
            
            temp = initial_temp
            
            while temp > min_temp:
                for _ in range(iterations_per_temp):
                    self.stats["iterations"] += 1
                    self.stats["function_evaluations"] += 1
                    
                    # Vizinho: flip um bit aleatório
                    neighbor = current.copy()
                    idx = random.randrange(n)
                    neighbor[idx] = 1 - neighbor[idx]
                    
                    neighbor_value = generator.evaluate_solution(problem, neighbor)
                    delta = neighbor_value - current_value
                    
                    if delta < 0 or random.random() < math.exp(-delta / temp):
                        current = neighbor
                        current_value = neighbor_value
                        
                        if current_value < best_overall:
                            best_overall = current_value
                            best_solution_overall = current.copy()
                            history.append(best_overall)
                
                temp *= cooling_rate
                
                if time.perf_counter() - start_time > self.config.max_time_seconds:
                    break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, best_overall, optimal, elapsed,
            converged=(best_solution_overall is not None),
            convergence_history=history
        )
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# GENETIC ALGORITHM
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_GA)
class GeneticAlgorithmSolver(BaseSolver):
    """Algoritmo Genético para otimização combinatória."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        params = self.config.parameters
        pop_size = params.get("pop_size", 100)
        elite_size = params.get("elite_size", 10)
        mutation_rate = params.get("mutation_rate", 0.1)
        crossover_rate = params.get("crossover_rate", 0.8)
        generations = params.get("generations", 200)
        tournament_size = params.get("tournament_size", 3)
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        n = problem.size
        
        # Inicializar população
        population = []
        for _ in range(pop_size):
            individual = [random.randint(0, 1) for _ in range(n)]
            fitness = generator.evaluate_solution(problem, individual)
            population.append((fitness, individual))
        
        population.sort(key=lambda x: x[0])  # Menor é melhor
        best_overall = population[0][0]
        best_individual = population[0][1].copy()
        history = [best_overall]
        
        for gen in range(generations):
            self.stats["iterations"] += 1
            
            # Avaliar fitness
            self.stats["function_evaluations"] += len(population)
            
            # Seleção + Crossover + Mutação
            new_population = []
            
            # Elitismo
            new_population.extend(population[:elite_size])
            
            while len(new_population) < pop_size:
                # Torneio
                parent1 = self._tournament_select(population, tournament_size)
                parent2 = self._tournament_select(population, tournament_size)
                
                # Crossover
                if random.random() < crossover_rate:
                    child = self._crossover(parent1[1], parent2[1])
                else:
                    child = parent1[1].copy()
                
                # Mutação
                for i in range(n):
                    if random.random() < mutation_rate:
                        child[i] = 1 - child[i]
                
                fitness = generator.evaluate_solution(problem, child)
                new_population.append((fitness, child))
            
            population = new_population
            population.sort(key=lambda x: x[0])
            
            if population[0][0] < best_overall:
                best_overall = population[0][0]
                best_individual = population[0][1].copy()
            
            history.append(best_overall)
            
            if time.perf_counter() - start_time > self.config.max_time_seconds:
                break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, best_overall, optimal, time.perf_counter() - start_time,
            converged=True, convergence_history=history
        )
    
    def _tournament_select(self, population, tournament_size):
        candidates = random.sample(population, min(tournament_size, len(population)))
        return min(candidates, key=lambda x: x[0])
    
    def _crossover(self, parent1, parent2):
        n = len(parent1)
        point = random.randint(1, n - 1)
        return parent1[:point] + parent2[point:]
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# TABU SEARCH
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_TABU)
class TabuSearchSolver(BaseSolver):
    """Tabu Search para otimização combinatória."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        params = self.config.parameters
        tabu_tenure = params.get("tabu_tenure", 10)
        neighborhood_size = params.get("neighborhood_size", 50)
        max_iterations = params.get("max_iterations", 1000)
        aspiration = params.get("aspiration", True)
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        n = problem.size
        
        # Solução inicial gulosa
        current = self._greedy_initial(problem, generator)
        current_value = generator.evaluate_solution(problem, current)
        
        best = current_value
        best_solution = current.copy()
        history = [best]
        
        tabu_list = []  # Lista de movimentos tabu
        
        for iteration in range(max_iterations):
            self.stats["iterations"] += 1
            
            # Gerar vizinhança
            best_neighbor = None
            best_neighbor_value = float("inf")
            best_move = None
            
            for _ in range(neighborhood_size):
                self.stats["function_evaluations"] += 1
                
                # Movimento: flip um bit
                idx = random.randrange(n)
                if (idx,) in tabu_list:
                    continue
                
                neighbor = current.copy()
                neighbor[idx] = 1 - neighbor[idx]
                neighbor_value = generator.evaluate_solution(problem, neighbor)
                
                # Critério de aspiração
                is_tabu = (idx,) in tabu_list
                if is_tabu and not (aspiration and neighbor_value < best):
                    continue
                
                if neighbor_value < best_neighbor_value:
                    best_neighbor_value = neighbor_value
                    best_neighbor = neighbor
                    best_move = (idx,)
            
            if best_neighbor is None:
                break
            
            current = best_neighbor
            current_value = best_neighbor_value
            
            if current_value < best:
                best = current_value
                best_solution = current.copy()
            
            history.append(best)
            
            # Atualizar lista tabu
            if best_move:
                tabu_list.append(best_move)
                if len(tabu_list) > tabu_tenure:
                    tabu_list.pop(0)
            
            if time.perf_counter() - start_time > self.config.max_time_seconds:
                break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, best, optimal, elapsed,
            converged=True, convergence_history=history
        )
    
    def _greedy_initial(self, problem, generator):
        n = problem.size
        best = None
        best_val = float("inf")
        
        for _ in range(10):
            cand = [random.randint(0, 1) for _ in range(n)]
            val = generator.evaluate_solution(problem, cand)
            if val < best_val:
                best_val = val
                best = cand
        return best
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# GREEDY CONSTRUCTIVE
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_GREEDY)
class GreedySolver(BaseSolver):
    """Construtivo guloso com busca local."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        n = problem.size
        
        # Construção gulosa
        current = [0] * n
        best_val = float("inf")
        best_sol = None
        history = []
        
        # Tentar múltiplos pontos de partida
        for start_idx in range(min(n, 10)):
            cand = [0] * n
            cand[start_idx] = 1
            
            improved = True
            while improved:
                improved = False
                best_delta = 0
                best_idx = -1
                
                for i in range(n):
                    neighbor = current.copy()
                    neighbor[i] = 1 - neighbor[i]
                    val = generator.evaluate_solution(problem, neighbor)
                    delta = val - generator.evaluate_solution(problem, current)
                    
                    if delta < best_delta:
                        best_delta = delta
                        best_idx = i
                        self.stats["function_evaluations"] += 1
                
                if best_idx >= 0:
                    current[best_idx] = 1 - current[best_idx]
                    improved = True
                    history.append(generator.evaluate_solution(problem, current))
            
            val = generator.evaluate_solution(problem, current)
            if val < best_val:
                best_val = val
                best_sol = current.copy()
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, best_val, optimal, elapsed,
            converged=(best_sol is not None),
            convergence_history=history
        )
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# MILP SOLVER (Gurobi/COPT/CBC via OR-Tools)
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_EXACT_MILP)
class MILPSolver(BaseSolver):
    """Solver MILP usando OR-Tools (CBC) ou Gurobi/COPT se disponível."""
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        try:
            from ortools.linear_solver import pywraplp
            solver_available = True
        except ImportError:
            solver_available = False
        
        if not solver_available:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message="OR-Tools não instalado"
            )
        
        # Para QUBO e Max-Cut, formular como MILP
        if problem.problem_type not in [ProblemType.QUBO, ProblemType.MAX_CUT, ProblemType.PORTFOLIO]:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"MILP não implementado para {problem.problem_type}"
            )
        
        n = problem.size
        params = problem.parameters
        
        # Criar solver
        solver = pywraplp.Solver.CreateSolver('CBC')
        if not solver:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message="CBC solver não disponível"
            )
        
        solver.SetTimeLimit(int(self.config.max_time_seconds * 1000))
        solver.SetNumThreads(self.config.num_threads)
        
        # Variáveis
        x = {}
        for i in range(n):
            x[i] = solver.IntVar(0, 1, f"x_{i}")
        
        # Função objetivo
        objective = solver.Objective()
        
        if problem.problem_type == ProblemType.QUBO:
            Q = params.get("Q", {})
            for (i, j), qij in Q.items():
                if i == j:
                    objective.SetCoefficient(x[i], qij)
                else:
                    # Linearizar x_i * x_j = y_ij
                    y = solver.IntVar(0, 1, f"y_{i}_{j}")
                    solver.Add(y <= x[i])
                    solver.Add(y <= x[j])
                    solver.Add(y >= x[i] + x[j] - 1)
                    objective.SetCoefficient(y, qij)
        elif problem.problem_type == ProblemType.MAX_CUT:
            weights = params.get("weights", {})
            for (u, v), w in weights.items():
                # Variável para indicar se aresta está no corte
                z = solver.IntVar(0, 1, f"z_{u}_{v}")
                solver.Add(z <= x[u] + x[v])
                solver.Add(z <= 2 - x[u] - x[v])
                solver.Add(z >= x[u] - x[v])
                solver.Add(z >= x[v] - x[u])
                objective.SetCoefficient(z, w)
        elif problem.problem_type == ProblemType.PORTFOLIO:
            Q = params.get("Q", {})
            budget = params.get("budget", n // 3)
            for (i, j), qij in Q.items():
                if i == j:
                    objective.SetCoefficient(x[i], qij)
                else:
                    y = solver.IntVar(0, 1, f"y_{i}_{j}")
                    solver.Add(y <= x[i])
                    solver.Add(y <= x[j])
                    solver.Add(y >= x[i] + x[j] - 1)
                    objective.SetCoefficient(y, qij)
            # Constraint orçamento
            solver.Add(sum(x[i] for i in range(n)) == budget)
        
        objective.SetMinimization()
        
        # Resolver
        status = solver.Solve()
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        if status == pywraplp.Solver.OPTIMAL or status == pywraplp.Solver.FEASIBLE:
            solution = [int(x[i].solution_value()) for i in range(n)]
            
            # Avaliar usando gerador
            generator = self._get_generator(problem.problem_type)
            value = generator.evaluate_solution(problem, solution) if generator else solver.Objective().Value()
            
            optimal = generator.get_optimal_value(problem) if generator else None
            
            return self._create_result(
                problem, value, optimal, elapsed,
                converged=(status == pywraplp.Solver.OPTIMAL),
                convergence_history=[value]
            )
        else:
            return self._create_result(
                problem, float("inf"), None, elapsed,
                converged=False, error_message=f"MILP status: {status}"
            )
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# QAOA-INSPIRED CLASSICAL (Tensor Network / Mean Field)
# ============================================================

@SolverRegistry.register(SolverType.CLASSICAL_QAOA_INSPIRED)
class QAOAInspiredClassicalSolver(BaseSolver):
    """
    Solver clássico inspirado em QAOA usando Mean Field / Tensor Network.
    Aproxima QAOA classicamente para comparação justa.
    """
    
    def solve(self, problem: ProblemInstance) -> BenchmarkResult:
        start_time = time.perf_counter()
        self.reset_stats()
        
        params = self.config.parameters
        p_layers = params.get("p_layers", 3)
        optimizer = params.get("optimizer", "COBYLA")
        max_iter = params.get("max_iter", 200)
        
        generator = self._get_generator(problem.problem_type)
        if generator is None:
            return self._create_result(
                problem, float("inf"), None, time.perf_counter() - start_time,
                converged=False, error_message=f"Gerador não disponível para {problem.problem_type}"
            )
        
        n = problem.size
        
        # Para Max-Cut: usar relaxação SDP / Goemans-Williamson + refinamento
        if problem.problem_type == ProblemType.MAX_CUT:
            return self._solve_maxcut_gw(problem, generator, start_time)
        
        # Para QUBO: usar relaxação espectral + arredondamento
        elif problem.problem_type in [ProblemType.QUBO, ProblemType.PORTFOLIO]:
            return self._solve_qubo_spectral(problem, generator, start_time)
        
        return self._create_result(
            problem, float("inf"), None, time.perf_counter() - start_time,
            converged=False, error_message=f"QAOA-inspired não implementado para {problem.problem_type}"
        )
    
    def _solve_maxcut_gw(self, problem, generator, start_time):
        """Goemans-Williamson + refinamento local."""
        import numpy as np
        
        n = problem.size
        params = problem.parameters
        edges = params["edges"]
        weights = params.get("weights", {})
        
        # Construir matriz de Laplaciano
        L = np.zeros((n, n))
        for u, v in edges:
            w = weights.get((u, v), 1.0)
            L[u, u] += w
            L[v, v] += w
            L[u, v] -= w
            L[v, u] -= w
        
        # Autovalor máximo do Laplaciano (aprox GW)
        eigvals, eigvecs = np.linalg.eigh(L)
        max_eigvec = eigvecs[:, -1]
        
        # Arredondamento aleatório hiperplano (GW)
        best_cut = -1
        best_sol = None
        
        for _ in range(100):
            r = np.random.randn(n)
            assignment = (max_eigvec @ r > 0).astype(int)
            cut_val = generator.evaluate_solution(problem, assignment.tolist())
            if cut_val > best_val:
                best_val = cut_val
                best_sol = assignment
        
        # Refinamento local
        improved = True
        current = best_sol
        current_val = best_val
        history = [current_val]
        
        while True:
            improved = False
            for i in range(len(current)):
                neighbor = current.copy()
                neighbor[i] = 1 - neighbor[i]
                val = self._get_generator(problem.problem_type).evaluate_solution(
                    problem, neighbor.tolist())
                if val > current_val:
                    current = neighbor
                    current_val = val
                    improved = True
                    history.append(current_val)
            if not improved:
                break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = self._get_generator(problem.problem_type).get_optimal_value(problem)
        
        return self._create_result(
            problem, current_val, optimal, elapsed,
            converged=True, convergence_history=history
        )
    
    def _solve_qubo_spectral(self, problem, generator, start_time):
        import numpy as np
        
        n = problem.size
        params = problem.parameters
        Q = params.get("Q", {})
        
        # Construir matriz Q completa
        Q_mat = np.zeros((n, n))
        for (i, j), qij in Q.items():
            Q_mat[i, j] = qij
            Q_mat[j, i] = qij
        
        # Relaxação espectral: autovetor principal
        eigvals, eigvecs = np.linalg.eigh(Q_mat)
        # Para minimização, usar autovetor do menor autovalor
        v = eigvecs[:, 0]
        
        # Arredondamento
        best_val = float("inf")
        best_sol = None
        
        for threshold in np.linspace(-2, 2, 50):
            assignment = (v > threshold).astype(int)
            val = generator.evaluate_solution(problem, assignment.tolist())
            if val < best_val:
                best_val = val
                best_sol = assignment
        
        # Refinamento local
        current = best_sol
        current_val = best_val
        history = [current_val]
        
        while True:
            improved = False
            for i in range(n):
                neighbor = current.copy()
                neighbor[i] = 1 - neighbor[i]
                val = generator.evaluate_solution(problem, neighbor)
                if val < current_val:
                    current = neighbor
                    current_val = val
                    improved = True
                    history.append(current_val)
            if not improved:
                break
        
        elapsed = time.perf_counter() - start_time
        self.stats["cpu_time"] = elapsed
        
        optimal = generator.get_optimal_value(problem)
        
        return self._create_result(
            problem, current_val, optimal, elapsed,
            converged=True, convergence_history=history
        )
    
    def _get_generator(self, problem_type):
        from qai_benchmark.problems import ProblemRegistry
        gen_class = ProblemRegistry.get(problem_type)
        if gen_class:
            return gen_class()
        return None


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "BruteForceSolver", "SimulatedAnnealingSolver", "GeneticAlgorithmSolver",
    "TabuSearchSolver", "GreedySolver", "MILPSolver", "QAOAInspiredClassicalSolver"
]