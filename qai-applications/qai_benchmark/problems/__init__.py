"""
Geradores de problemas de otimização para benchmark.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple, Set
import random
import math
import numpy as np
from qai_benchmark.core import (
    ProblemType, ProblemInstance, BaseProblemGenerator, ProblemRegistry
)


# ============================================================
# UTILITÁRIOS DE GRAFOS
# ============================================================

def generate_random_graph(n: int, density: float, seed: int, 
                          weighted: bool = True, 
                          weight_range: Tuple[float, float] = (0.1, 10.0)) -> Dict:
    """Gera grafo aleatório (adjacência)."""
    rng = random.Random(seed)
    np_rng = np.random.RandomState(seed)
    
    edges = []
    weights = {}
    
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < density:
                edges.append((i, j))
                if weighted:
                    w = rng.uniform(*weight_range)
                    weights[(i, j)] = w
                    weights[(j, i)] = w
    
    return {
        "n": n,
        "edges": edges,
        "weights": weights,
        "adjacency": {i: [] for i in range(n)}
    }


def build_adjacency(edges: List[Tuple[int, int]], n: int) -> Dict[int, List[int]]:
    """Constrói lista de adjacência."""
    adj = {i: [] for i in range(n)}
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    return adj


# ============================================================
# MAX-CUT
# ============================================================

@ProblemRegistry.register(ProblemType.MAX_CUT)
class MaxCutGenerator(BaseProblemGenerator):
    """Gerador de instâncias Max-Cut."""
    
    def generate(self, size: int, seed: int, 
                 density: float = 0.5,
                 weighted: bool = True,
                 **kwargs) -> ProblemInstance:
        graph = generate_random_graph(size, density, seed, weighted)
        
        # Construir adjacência
        adj = build_adjacency(graph["edges"], size)
        graph["adjacency"] = adj
        
        # Para grafos pequenos, calcular ótimo via força bruta
        optimal = None
        if size <= 16:
            optimal = self._brute_force_maxcut(graph)
        
        return ProblemInstance(
            problem_type=ProblemType.MAX_CUT,
            size=size,
            seed=seed,
            density=density,
            parameters={
                "weighted": weighted,
                "edges": graph["edges"],
                "weights": graph["weights"],
                "adjacency": adj
            },
            optimal_value=optimal,
            metadata={"num_edges": len(graph["edges"])}
        )
    
    def _brute_force_maxcut(self, graph: Dict) -> float:
        """Força bruta para Max-Cut (apenas n <= 16)."""
        n = graph["n"]
        edges = graph["edges"]
        weights = graph.get("weights", {})
        
        best = -float("inf")
        for mask in range(1 << n):
            cut_value = 0
            for u, v in edges:
                if ((mask >> u) & 1) != ((mask >> v) & 1):
                    w = weights.get((u, v), 1.0)
                    cut_value += w
            best = max(best, cut_value)
        return best
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        """Avalia corte: solution é lista de 0/1 para cada nó."""
        params = problem.parameters
        edges = params["edges"]
        weights = params.get("weights", {})
        
        cut_value = 0.0
        for u, v in edges:
            if solution[u] != solution[v]:
                w = weights.get((u, v), 1.0)
                cut_value += w
        return cut_value


# ============================================================
# QUBO (Quadratic Unconstrained Binary Optimization)
# ============================================================

@ProblemRegistry.register(ProblemType.QUBO)
class QUBOGenerator(BaseProblemGenerator):
    """Gerador de instâncias QUBO."""
    
    def generate(self, size: int, seed: int,
                 density: float = 0.3,
                 weight_range: Tuple[float, float] = (-1.0, 1.0),
                 **kwargs) -> ProblemInstance:
        rng = random.Random(seed)
        
        # Matriz Q (upper triangular)
        Q = {}
        for i in range(size):
            for j in range(i, size):
                if rng.random() < density:
                    Q[(i, j)] = rng.uniform(*weight_range)
        
        # Tentar resolver exato para tamanhos pequenos
        optimal = None
        if size <= 20:
            optimal = self._brute_force_qubo(Q, size)
        
        return ProblemInstance(
            problem_type=ProblemType.QUBO,
            size=size,
            seed=seed,
            density=density,
            parameters={
                "Q": Q,
                "weight_range": weight_range
            },
            optimal_value=optimal,
            metadata={"num_terms": len(Q)}
        )
    
    def _brute_force_qubo(self, Q: Dict, n: int) -> float:
        """Força bruta para QUBO."""
        best = float("inf")
        for mask in range(1 << n):
            x = [(mask >> i) & 1 for i in range(n)]
            val = 0.0
            for (i, j), qij in Q.items():
                val += qij * x[i] * x[j]
            best = min(best, val)
        return best
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        Q = problem.parameters["Q"]
        val = 0.0
        for (i, j), qij in Q.items():
            val += qij * solution[i] * solution[j]
        return val


# ============================================================
# TSP (Traveling Salesman Problem)
# ============================================================

@ProblemRegistry.register(ProblemType.TSP)
class TSPGenerator(BaseProblemGenerator):
    """Gerador de instâncias TSP (formulação QUBO)."""
    
    def generate(self, size: int, seed: int,
                 coord_range: Tuple[float, float] = (0.0, 100.0),
                 **kwargs) -> ProblemInstance:
        rng = random.Random(seed)
        
        # Gerar coordenadas das cidades
        coords = [(rng.uniform(*coord_range), rng.uniform(*coord_range)) 
                  for _ in range(size)]
        
        # Matriz de distâncias
        distances = {}
        for i in range(size):
            for j in range(size):
                if i != j:
                    dx = coords[i][0] - coords[j][0]
                    dy = coords[i][1] - coords[j][1]
                    distances[(i, j)] = math.sqrt(dx*dx + dy*dy)
        
        # Ótimo conhecido via Held-Karp (apenas n <= 12)
        optimal = None
        if size <= 12:
            optimal = self._held_karp(distances, size)
        
        return ProblemInstance(
            problem_type=ProblemType.TSP,
            size=size,
            seed=seed,
            parameters={
                "coords": coords,
                "distances": distances
            },
            optimal_value=optimal,
            metadata={"num_cities": size}
        )
    
    def _held_karp(self, distances: Dict, n: int) -> float:
        """Held-Karp DP para TSP exato."""
        # DP[mask][i] = custo mínimo para visitar máscara terminando em i
        dp = {}
        for i in range(1, n):
            dp[(1 << i, i)] = distances[(0, i)]
        
        for mask in range(1 << n):
            if mask & 1 == 0:  # Cidade 0 deve estar no caminho
                continue
            for u in range(1, n):
                if not (mask & (1 << u)):
                    continue
                prev_mask = mask ^ (1 << u)
                if prev_mask == 0:
                    continue
                best = float("inf")
                for v in range(1, n):
                    if not (prev_mask & (1 << v)):
                        continue
                    val = dp.get((prev_mask, v), float("inf")) + distances.get((v, u), float("inf"))
                    best = min(best, val)
                if best < float("inf"):
                    dp[(mask, u)] = best
        
        full_mask = (1 << n) - 1
        best = float("inf")
        for u in range(1, n):
            val = dp.get((full_mask, u), float("inf")) + distances.get((u, 0), float("inf"))
            best = min(best, val)
        return best
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        """Avalia tour: solution é permutação das cidades."""
        distances = problem.parameters["distances"]
        n = problem.size
        
        if len(solution) != n:
            return float("inf")
        
        # Verificar se é permutação válida
        if set(solution) != set(range(n)):
            return float("inf")
        
        cost = 0.0
        for i in range(n):
            u = solution[i]
            v = solution[(i + 1) % n]
            cost += distances.get((u, v), float("inf"))
        return cost


# ============================================================
# PORTFOLIO OPTIMIZATION (Markowitz QUBO)
# ============================================================

@ProblemRegistry.register(ProblemType.PORTFOLIO)
class PortfolioGenerator(BaseProblemGenerator):
    """Gerador de otimização de portfólio (formulação QUBO)."""
    
    def generate(self, size: int, seed: int,
                 risk_aversion: float = 1.0,
                 budget: int = None,  # Número de ativos a selecionar
                 return_range: Tuple[float, float] = (0.05, 0.20),
                 vol_range: Tuple[float, float] = (0.10, 0.40),
                 corr_range: Tuple[float, float] = (-0.3, 0.7),
                 **kwargs) -> ProblemInstance:
        rng = random.Random(seed)
        np_rng = np.random.RandomState(seed)
        
        if budget is None:
            budget = max(1, size // 3)
        
        # Retornos esperados
        returns = [rng.uniform(*return_range) for _ in range(size)]
        
        # Matriz de covariância
        # Gerar matriz de correlação válida
        A = np_rng.randn(size, size)
        corr = np.corrcoef(A)
        corr = np.clip(corr, *corr_range)
        np.fill_diagonal(corr, 1.0)
        
        vols = [rng.uniform(*vol_range) for _ in range(size)]
        cov = np.outer(vols, vols) * corr
        
        # Formulação QUBO: max Σ r_i x_i - λ Σ Σ cov_ij x_i x_j
        # s.t. Σ x_i = budget
        # Penalty para constraint: P * (Σ x_i - budget)^2
        penalty = 10.0 * max(returns) * size
        
        Q = {}
        for i in range(size):
            # Termo linear: -return + penalty * (1 - 2*budget)
            Q[(i, i)] = -returns[i] + penalty * (1 - 2 * budget)
            for j in range(i + 1, size):
                # Termo quadrático: risk_aversion * cov_ij + 2 * penalty
                Q[(i, j)] = risk_aversion * cov[i, j] + 2 * penalty
        
        # Ótimo via força bruta para pequenos
        optimal = None
        if size <= 16:
            optimal = self._brute_force_portfolio(Q, returns, size, budget)
        
        return ProblemInstance(
            problem_type=ProblemType.PORTFOLIO,
            size=size,
            seed=seed,
            parameters={
                "Q": Q,
                "returns": returns,
                "covariance": cov.tolist(),
                "budget": budget,
                "risk_aversion": risk_aversion,
                "penalty": penalty
            },
            optimal_value=optimal,
            metadata={"budget": budget, "risk_aversion": risk_aversion}
        )
    
    def _brute_force_portfolio(self, Q: Dict, returns: List[float], 
                               n: int, budget: int) -> float:
        best = float("inf")
        for mask in range(1 << n):
            if bin(mask).count("1") != budget:
                continue
            x = [(mask >> i) & 1 for i in range(n)]
            val = 0.0
            for (i, j), qij in Q.items():
                val += qij * x[i] * x[j]
            best = min(best, val)
        return best
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        params = problem.parameters
        Q = params["Q"]
        budget = params["budget"]
        
        if sum(solution) != budget:
            return float("inf")
        
        val = 0.0
        for (i, j), qij in Q.items():
            val += qij * solution[i] * solution[j]
        return val


# ============================================================
# MAX INDEPENDENT SET (MIS)
# ============================================================

@ProblemRegistry.register(ProblemType.MIS)
class MISGenerator(BaseProblemGenerator):
    """Gerador de Maximum Independent Set."""
    
    def generate(self, size: int, seed: int,
                 density: float = 0.3,
                 **kwargs) -> ProblemInstance:
        graph = generate_random_graph(size, density, seed, weighted=False)
        adj = build_adjacency(graph["edges"], size)
        graph["adjacency"] = adj
        
        # MIS pode ser resolvido exato para n <= 25 via branch and bound
        optimal = None
        if size <= 20:
            optimal = self._branch_and_bound_mis(graph)
        
        return ProblemInstance(
            problem_type=ProblemType.MIS,
            size=size,
            seed=seed,
            density=density,
            parameters={
                "edges": graph["edges"],
                "adjacency": adj
            },
            optimal_value=optimal,
            metadata={"num_edges": len(graph["edges"])}
        )
    
    def _branch_and_bound_mis(self, graph: Dict) -> float:
        """Branch and bound para MIS."""
        n = graph["n"]
        adj = graph["adjacency"]
        
        best = 0
        
        def dfs(v: int, current_set: Set[int], candidates: Set[int]):
            nonlocal best
            if len(current_set) + len(candidates) <= best:
                return
            if not candidates:
                best = max(best, len(current_set))
                return
            
            # Escolher vértice com maior grau nos candidatos
            v = max(candidates, key=lambda x: len(adj[x] & candidates))
            
            # Branch 1: incluir v
            new_candidates = candidates - {v} - adj[v]
            dfs(v + 1, current_set | {v}, new_candidates)
            
            # Branch 2: excluir v
            dfs(v + 1, current_set, candidates - {v})
        
        dfs(0, set(), set(range(graph["n"])))
        return float(best)
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        params = problem.parameters
        adj = params["adjacency"]
        
        # Verificar se é conjunto independente
        for u in range(problem.size):
            if solution[u] == 1:
                for v in adj[u]:
                    if solution[v] == 1:
                        return float("-inf")  # Inválido
        
        return float(sum(solution))


# ============================================================
# MIN VERTEX COVER
# ============================================================

@ProblemRegistry.register(ProblemType.MIN_VERTEX_COVER)
class MinVertexCoverGenerator(BaseProblemGenerator):
    """Gerador de Minimum Vertex Cover (complementar de MIS)."""
    
    def generate(self, size: int, seed: int,
                 density: float = 0.3,
                 **kwargs) -> ProblemInstance:
        mis_gen = MISGenerator()
        mis_problem = mis_gen.generate(size, seed, density)
        
        # MVC = n - MIS
        optimal = None
        if mis_problem.optimal_value is not None:
            optimal = float(size - mis_problem.optimal_value)
        
        return ProblemInstance(
            problem_type=ProblemType.MIN_VERTEX_COVER,
            size=size,
            seed=seed,
            density=density,
            parameters=mis_problem.parameters,
            optimal_value=optimal,
            metadata=mis_problem.metadata
        )
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        params = problem.parameters
        edges = params["edges"]
        
        # Verificar se cobre todas as arestas
        for u, v in edges:
            if solution[u] == 0 and solution[v] == 0:
                return float("inf")  # Aresta não coberta
        
        return float(sum(solution))


# ============================================================
# GRAPH COLORING (3-coloring como QUBO)
# ============================================================

@ProblemRegistry.register(ProblemType.GRAPH_COLORING)
class GraphColoringGenerator(BaseProblemGenerator):
    """Gerador de Graph 3-Coloring como QUBO."""
    
    def generate(self, size: int, seed: int,
                 density: float = 0.2,
                 num_colors: int = 3,
                 **kwargs) -> ProblemInstance:
        graph = generate_random_graph(size, density, seed, weighted=False)
        adj = build_adjacency(graph["edges"], size)
        graph["adjacency"] = adj
        
        # QUBO para k-coloring:
        # x_{v,c} = 1 se vértice v tem cor c
        # Constraint 1: Cada vértice tem exatamente uma cor
        # Constraint 2: Vértices adjacentes não têm a mesma cor
        
        n_vars = size * num_colors
        
        def var_idx(v: int, c: int) -> int:
            return v * num_colors + c
        
        Q = {}
        penalty = 10.0
        
        # Constraint 1: Exatamente uma cor por vértice
        for v in range(size):
            for c1 in range(num_colors):
                Q[(var_idx(v, c1), var_idx(v, c1))] = -penalty
                for c2 in range(c1 + 1, num_colors):
                    Q[(var_idx(v, c1), var_idx(v, c2))] = 2 * penalty
        
        # Constraint 2: Adjacentes não têm mesma cor
        for u, v in graph["edges"]:
            for c in range(num_colors):
                Q[(var_idx(u, c), var_idx(v, c))] = penalty
        
        optimal = None
        if size <= 8:  # Muito caro
            pass
        
        return ProblemInstance(
            problem_type=ProblemType.GRAPH_COLORING,
            size=size,
            seed=seed,
            density=density,
            parameters={
                "Q": Q,
                "num_colors": num_colors,
                "edges": graph["edges"],
                "adjacency": adj
            },
            optimal_value=optimal,
            metadata={"num_edges": len(graph["edges"]), "num_colors": num_colors}
        )
    
    def get_optimal_value(self, problem: ProblemInstance) -> Optional[float]:
        return problem.optimal_value
    
    def evaluate_solution(self, problem: ProblemInstance, solution: List[int]) -> float:
        params = problem.parameters
        num_colors = params["num_colors"]
        adj = params["adjacency"]
        
        # Decodificar solução
        colors = {}
        for v in range(problem.size):
            for c in range(num_colors):
                idx = v * num_colors + c
                if idx < len(solution) and solution[idx] == 1:
                    colors[v] = c
                    break
        
        if len(colors) != problem.size:
            return float("inf")
        
        # Verificar adjacências
        for u in range(problem.size):
            for v in adj[u]:
                if colors.get(u) == colors.get(v):
                    return float("inf")
        
        return 0.0  # Válido


# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    "MaxCutGenerator", "QUBOGenerator", "TSPGenerator",
    "PortfolioGenerator", "MISGenerator", "MinVertexCoverGenerator",
    "GraphColoringGenerator"
]