"""
H5 - Conservadorismo vs Paralelismo de Busca

Testa a limitação declarada pela Anthropic (vídeo 8:27-8:59):
- Modelo inicial era excessivamente conservador: duvidava de ganhos bem fundamentados,
  checava designs 2-3 vezes, enviesava busca para abordagens já estabelecidas
- Solução: várias abordagens qualitativamente diferentes em paralelo + "empurrões" ocasionais

Simulação em Python puro:
- Espaço de busca: circuitos quânticos para inversão modular (div steps) em GF(p)
- Dois agentes: CONSERVADOR (single-thread, high threshold) vs PARALELO (4 estratégias)
- Métrica: melhor score (qubits x portas) encontrado por orçamento fixo de avaliações
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Tuple, Callable, Optional
import random
import math
from enum import Enum


# ---------------------------------------------------------------------------
# 1. Espaço de Busca: Circuitos para Inversão Modular
# ---------------------------------------------------------------------------

class StrategyType(Enum):
    """Tipos de estratégia de design de circuito."""
    EEA_CLASSIC = "eea_classic"           # Euclidiano Estendido padrão
    BM_STYLE = "bm_style"                 # Berlekamp-Massey style
    FERMAT = "fermat"                     # Teorema de Fermat (a^(p-2))
    DIV_STEPS = "div_steps"               # Div steps (Anthropic)
    HYBRID = "hybrid"                     # Híbrido adaptativo


@dataclass
class CircuitDesign:
    """Representa um design de circuito candidato."""
    strategy: StrategyType
    params: dict                          # parâmetros da estratégia
    gates_toffoli: int                    # custo em portas Toffoli
    gates_cnot: int = 0
    gates_single: int = 0
    correct: bool = True                  # passa verificação
    verified: bool = False                # passou no avaliador independente

    def total_gates(self) -> int:
        return self.gates_toffoli + self.gates_cnot + self.gates_single

    def score(self) -> float:
        """Score = qubits * portas (proxy do vídeo)."""
        qubits = self.params.get('qubits', 5)
        return qubits * self.total_gates()

    def __lt__(self, other: 'CircuitDesign') -> bool:
        return self.score() < other.score()


# Simulador de "avaliador independente" (proxy Qiskit Aer)
class Evaluator:
    """Avaliador independente - verifica corretude e pontua."""

    def __init__(self, mod: int = 17, n_bits: int = 5):
        self.mod = mod
        self.n_bits = n_bits
        self.eval_count = 0

    def evaluate(self, design: CircuitDesign) -> CircuitDesign:
        """Executa verificação de corretude e retorna design atualizado."""
        self.eval_count += 1

        # Verificar corretude matemática
        design.correct = self._verify_correctness(design)
        design.verified = True

        # Se incorreto, penalizar score severamente
        if not design.correct:
            design.gates_toffoli *= 100  # penalidade

        return design

    def _verify_correctness(self, design: CircuitDesign) -> bool:
        """Verifica se o design produz inversos corretos para todos os elementos."""
        # Simulação simplificada: cada estratégia tem taxa de sucesso base
        success_rates = {
            StrategyType.EEA_CLASSIC: 1.0,
            StrategyType.BM_STYLE: 1.0,
            StrategyType.FERMAT: 1.0,
            StrategyType.DIV_STEPS: 0.95,   # novo, pode ter edge cases
            StrategyType.HYBRID: 0.90,      # experimental
        }
        base_rate = success_rates.get(design.strategy, 0.5)

        # Variação baseada em parâmetros
        param_bonus = design.params.get('optimization_level', 0) * 0.02
        final_rate = min(1.0, base_rate + param_bonus)

        return random.random() < final_rate


# ---------------------------------------------------------------------------
# 2. Geradores de Design (Proponentes)
# ---------------------------------------------------------------------------

class DesignGenerator:
    """Gera designs de circuito baseados em estratégia."""

    BASE_COSTS = {
        StrategyType.EEA_CLASSIC:    {'toffoli': 120, 'cnot': 60, 'single': 30, 'qubits': 5},
        StrategyType.BM_STYLE:       {'toffoli': 95,  'cnot': 50, 'single': 25, 'qubits': 5},
        StrategyType.FERMAT:         {'toffoli': 160, 'cnot': 80, 'single': 40, 'qubits': 5},
        StrategyType.DIV_STEPS:      {'toffoli': 40,  'cnot': 25, 'single': 15, 'qubits': 6},
        StrategyType.HYBRID:         {'toffoli': 60,  'cnot': 35, 'single': 20, 'qubits': 7},
    }

    # Variação estocástica (simula criatividade do modelo)
    VARIATION = 0.15

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)
        self.generation_count = 0

    def generate(self, strategy: StrategyType, optimization_level: int = 0) -> CircuitDesign:
        """Gera um design para a estratégia dada."""
        self.generation_count += 1
        base = self.BASE_COSTS[strategy].copy()

        # Aplicar otimização (reduz portas)
        opt_factor = 1.0 - (optimization_level * 0.08)  # 8% por nível
        opt_factor = max(0.5, opt_factor)  # piso em 50%

        # Variação estocástica
        variation = 1.0 + self.rng.uniform(-self.VARIATION, self.VARIATION)

        design = CircuitDesign(
            strategy=strategy,
            params={
                'qubits': base['qubits'],
                'optimization_level': optimization_level,
                'generation': self.generation_count,
            },
            gates_toffoli=int(base['toffoli'] * opt_factor * variation),
            gates_cnot=int(base['cnot'] * opt_factor * variation),
            gates_single=int(base['single'] * opt_factor * variation),
        )
        return design

    def generate_batch(self, strategies: List[StrategyType],
                       optimization_level: int = 0) -> List[CircuitDesign]:
        """Gera um design para cada estratégia."""
        return [self.generate(s, optimization_level) for s in strategies]


# ---------------------------------------------------------------------------
# 3. Agentes de Busca
# ---------------------------------------------------------------------------

class SearchAgent:
    """Agente de busca abstrato."""

    def __init__(self, evaluator: Evaluator, generator: DesignGenerator,
                 name: str, budget: int):
        self.evaluator = evaluator
        self.generator = generator
        self.name = name
        self.budget = budget          # orçamento de avaliações
        self.spent = 0
        self.best_design: Optional[CircuitDesign] = None
        self.history: List[CircuitDesign] = []

    def search(self) -> CircuitDesign:
        raise NotImplementedError

    def _eval_and_track(self, design: CircuitDesign) -> CircuitDesign:
        """Avalia e atualiza melhor design."""
        evaluated = self.evaluator.evaluate(design)
        self.spent += 1
        self.history.append(evaluated)

        if evaluated.correct and evaluated.verified:
            if self.best_design is None or evaluated.score() < self.best_design.score():
                self.best_design = evaluated

        return evaluated


class ConservativeAgent(SearchAgent):
    """
    Agente CONSERVADOR (single-thread, high threshold):
    - Gera UM design por iteração
    - Só aceita se for MELHOR que o melhor atual (threshold alto)
    - Re-verifica designs promissores 2-3 vezes
    - Tendência a ficar em ótimos locais
    """

    def __init__(self, evaluator: Evaluator, generator: DesignGenerator,
                 budget: int, reverify_threshold: float = 0.9):
        super().__init__(evaluator, generator, "Conservative", budget)
        self.reverify_threshold = reverify_threshold
        self.current_strategy = StrategyType.EEA_CLASSIC
        self.optimization_level = 0
        self.stuck_count = 0

    def search(self) -> CircuitDesign:
        print(f"\n[{self.name}] Iniciando busca com orçamento de {self.budget} avaliações")

        # Estratégia inicial
        design = self.generator.generate(self.current_strategy, self.optimization_level)
        evaluated = self._eval_and_track(design)

        while self.spent < self.budget:
            # Tentar melhorar design atual
            improved = False

            # Opção 1: Aumentar nível de otimização na mesma estratégia
            if self.optimization_level < 5:
                candidate = self.generator.generate(
                    self.current_strategy, self.optimization_level + 1)
                evaluated_candidate = self._eval_and_track(candidate)

                # Threshold alto: só aceita se MELHOR que atual
                if evaluated_candidate.correct and evaluated_candidate.score() < self.best_design.score() * self.reverify_threshold:
                    # Re-verificar 2-3 vezes (conservadorismo)
                    for _ in range(2):
                        recheck = self._eval_and_track(
                            self.generator.generate(self.current_strategy, self.optimization_level + 1))
                    self.optimization_level += 1
                    improved = True
                    self.stuck_count = 0
                    print(f"  [{self.name}] Otimização nível {self.optimization_level} aceita (score={self.best_design.score():.0f})")

            # Opção 2: Tentar estratégia diferente (raramente)
            if not improved and self.stuck_count >= 3:
                strategies = list(StrategyType)
                strategies.remove(self.current_strategy)
                new_strat = self.generator.rng.choice(strategies)
                candidate = self.generator.generate(new_strat, 0)
                evaluated_candidate = self._eval_and_track(candidate)

                if evaluated_candidate.correct and evaluated_candidate.score() < self.best_design.score() * self.reverify_threshold:
                    self.current_strategy = new_strat
                    self.optimization_level = 0
                    improved = True
                    self.stuck_count = 0
                    print(f"  [{self.name}] Mudou estratégia para {new_strat.value} (score={self.best_design.score():.0f})")
                else:
                    self.stuck_count += 1
            elif not improved:
                self.stuck_count += 1

            # Se não melhorou, tentar pequena variação
            if not improved and self.spent < self.budget:
                candidate = self.generator.generate(self.current_strategy, self.optimization_level)
                _ = self._eval_and_track(candidate)

        return self.best_design


class ParallelAgent(SearchAgent):
    """
    Agente PARALELO (múltiplas abordagens simultâneas):
    - Mantém 4 estratégias ativas em paralelo
    - Cada uma explora independentemente
    - "Empurrões" ocasionais: aumenta otimização em estratégia aleatória
    - Seleciona o melhor entre todas ao final
    """

    def __init__(self, evaluator: Evaluator, generator: DesignGenerator,
                 budget: int, n_parallel: int = 4):
        super().__init__(evaluator, generator, "Parallel", budget)
        self.n_parallel = n_parallel
        self.parallel_strategies: List[Tuple[StrategyType, int]] = []  # (strat, opt_level)
        self.parallel_best: List[Optional[CircuitDesign]] = [None] * n_parallel

    def search(self) -> CircuitDesign:
        print(f"\n[{self.name}] Iniciando busca paralela ({self.n_parallel} threads) com orçamento {self.budget}")

        # Inicializar: uma estratégia diferente por thread
        all_strategies = list(StrategyType)
        self.generator.rng.shuffle(all_strategies)
        self.parallel_strategies = [(all_strategies[i % len(all_strategies)], 0)
                                     for i in range(self.n_parallel)]
        self.parallel_best = [None] * self.n_parallel

        # Avaliação inicial para cada thread
        for i, (strat, opt) in enumerate(self.parallel_strategies):
            design = self.generator.generate(strat, opt)
            evaluated = self._eval_and_track(design)
            self.parallel_best[i] = evaluated

        round_num = 0
        while self.spent < self.budget:
            round_num += 1

            # Cada thread tenta melhorar sua estratégia
            for i in range(self.n_parallel):
                if self.spent >= self.budget:
                    break

                strat, opt = self.parallel_strategies[i]
                current_best = self.parallel_best[i]

                # Tentar aumentar otimização
                if opt < 5:
                    candidate = self.generator.generate(strat, opt + 1)
                    evaluated = self._eval_and_track(candidate)

                    if evaluated.correct and (current_best is None or evaluated.score() < current_best.score()):
                        self.parallel_strategies[i] = (strat, opt + 1)
                        self.parallel_best[i] = evaluated
                        print(f"  [{self.name}] Thread {i} ({strat.value}): opt {opt}->{opt+1}, score={evaluated.score():.0f}")

            # "Empurrão" ocasional: perturbar uma thread aleatória
            if round_num % 5 == 0 and self.spent < self.budget:
                push_thread = self.generator.rng.randrange(self.n_parallel)
                new_strat = self.generator.rng.choice(list(StrategyType))
                print(f"  [{self.name}] EMPURRÃO: Thread {push_thread} -> {new_strat.value}")
                candidate = self.generator.generate(new_strat, 0)
                evaluated = self._eval_and_track(candidate)
                if evaluated.correct:
                    self.parallel_strategies[push_thread] = (new_strat, 0)
                    self.parallel_best[push_thread] = evaluated

        # Selecionar globalmente o melhor
        valid_bests = [d for d in self.parallel_best if d is not None and d.correct]
        if valid_bests:
            self.best_design = min(valid_bests, key=lambda d: d.score())

        print(f"  [{self.name}] Melhor final: {self.best_design.strategy.value if self.best_design else 'N/A'} score={self.best_design.score() if self.best_design else 'N/A':.0f}")
        return self.best_design


# ---------------------------------------------------------------------------
# 4. Experimento Principal
# ---------------------------------------------------------------------------

def run_h5_experiment() -> None:
    print("=" * 70)
    print("H5 - Conservadorismo vs Paralelismo de Busca")
    print("Baseado na limitação declarada pela Anthropic (vídeo 8:27-8:59)")
    print("=" * 70)

    # Configurações
    MOD = 17
    N_BITS = 5
    BUDGET = 200          # orçamento de avaliações por agente
    N_RUNS = 10           # execuções independentes para estatística

    print(f"\nConfiguração:")
    print(f"  Corpo: GF({MOD}), n_bits={N_BITS}")
    print(f"  Orçamento por agente: {BUDGET} avaliações")
    print(f"  Execuções independentes: {N_RUNS}")
    print(f"  Estratégias disponíveis: {[s.value for s in StrategyType]}")

    results = []

    for run in range(N_RUNS):
        print(f"\n{'='*50}")
        print(f"EXECUÇÃO {run + 1}/{N_RUNS}")
        print(f"{'='*50}")

        # Seed diferente por execução
        seed = 1000 + run
        evaluator = Evaluator(MOD, N_BITS)
        generator = DesignGenerator(seed)

        # Agente Conservador
        conservative = ConservativeAgent(evaluator, generator, BUDGET)
        best_conservative = conservative.search()
        cons_score = best_conservative.score() if best_conservative else float('inf')
        cons_evals = conservative.evaluator.eval_count

        # Resetar contador de avaliações para o paralelo
        evaluator = Evaluator(MOD, N_BITS)
        generator = DesignGenerator(seed + 500)  # seed diferente

        # Agente Paralelo
        parallel = ParallelAgent(evaluator, generator, BUDGET, n_parallel=4)
        best_parallel = parallel.search()
        par_score = best_parallel.score() if best_parallel else float('inf')
        par_evals = parallel.evaluator.eval_count

        # Baseline: melhor possível teórico (Div Steps otimizado)
        baseline_design = CircuitDesign(
            strategy=StrategyType.DIV_STEPS,
            params={'qubits': 6, 'optimization_level': 5},
            gates_toffoli=25, gates_cnot=15, gates_single=10
        )
        baseline_score = baseline_design.score()

        results.append({
            'run': run + 1,
            'conservative_score': cons_score,
            'parallel_score': par_score,
            'baseline_score': baseline_score,
            'cons_evals': cons_evals,
            'par_evals': par_evals,
            'conservative_strat': best_conservative.strategy.value if best_conservative else 'FAIL',
            'parallel_strat': best_parallel.strategy.value if best_parallel else 'FAIL',
            'improvement_pct': ((cons_score - par_score) / cons_score * 100) if cons_score > 0 else 0,
        })

        print(f"\n  Resultado Run {run+1}:")
        print(f"    Conservative: {cons_score:.0f} ({best_conservative.strategy.value if best_conservative else 'FAIL'})")
        print(f"    Parallel:     {par_score:.0f} ({best_parallel.strategy.value if best_parallel else 'FAIL'})")
        print(f"    Baseline:     {baseline_score:.0f}")
        print(f"    Melhoria Parallel vs Conservative: {results[-1]['improvement_pct']:.1f}%")

    # Estatísticas agregadas
    print(f"\n{'='*70}")
    print("ESTATÍSTICAS AGREGADAS")
    print(f"{'='*70}")

    cons_scores = [r['conservative_score'] for r in results]
    par_scores = [r['parallel_score'] for r in results]
    improvements = [r['improvement_pct'] for r in results]

    avg_cons = sum(cons_scores) / len(cons_scores)
    avg_par = sum(par_scores) / len(par_scores)
    avg_imp = sum(improvements) / len(improvements)

    # Contar vitórias
    par_wins = sum(1 for r in results if r['parallel_score'] < r['conservative_score'])
    cons_wins = sum(1 for r in results if r['conservative_score'] < r['parallel_score'])
    ties = N_RUNS - par_wins - cons_wins

    print(f"\n  Conservative médio: {avg_cons:.0f}")
    print(f"  Parallel médio:     {avg_par:.0f}")
    print(f"  Baseline (Div Steps): {baseline_score:.0f}")
    print(f"  Melhoria média Parallel vs Conservative: {avg_imp:.1f}%")
    print(f"  Vitórias Parallel:  {par_wins}/{N_RUNS}")
    print(f"  Vitórias Conservative: {cons_wins}/{N_RUNS}")
    print(f"  Empates:            {ties}/{N_RUNS}")

    # Diversidade de estratégias encontradas
    cons_strats = set(r['conservative_strat'] for r in results)
    par_strats = set(r['parallel_strat'] for r in results)
    print(f"\n  Estratégias Conservative: {cons_strats}")
    print(f"  Estratégias Parallel:     {par_strats}")

    # Veredito
    print(f"\n{'='*70}")
    print("VEREDITO HIPÓTESE H5")
    print(f"{'='*70}")

    if avg_imp > 10 and par_wins > cons_wins:
        print("✓ CONFIRMADA: Paralelismo supera conservadorismo consistentemente")
        print(f"  Melhoria média: {avg_imp:.1f}%")
        print(f"  Paralelo venceu em {par_wins}/{N_RUNS} execuções")
        print(f"  Maior diversidade de estratégias exploradas: {len(par_strats)} vs {len(cons_strats)}")
    elif avg_imp > 0 and par_wins >= cons_wins:
        print("~ PARCIAL: Paralelismo ligeiramente melhor, mas não decisivo")
        print(f"  Melhoria média: {avg_imp:.1f}%")
        print("  Pode precisar de mais threads ou orçamento maior")
    else:
        print("✗ NÃO CONFIRMADA: Conservadorismo não foi superado pelo paralelismo")

    # Análise conexão com vídeo
    print(f"\n{'='*70}")
    print("CONEXÃO COM VÍDEO ANTHROPIC (8:27-8:59)")
    print(f"{'='*70}")
    print("Vídeo relata:")
    print("  - Modelo era 'conservador demais', duvidava de ganhos bem fundamentados")
    print("  - 'Checava duas ou três vezes designs que provavelmente estavam certos'")
    print("  - 'Enviou a busca para abordagens já estabelecidas'")
    print("  - Solução: 'Várias abordagens qualitativamente diferentes em paralelo'")
    print("  - '+ um empurrãozinho ocasional para ampliar a busca'")
    print()
    print("Nossa simulação:")
    print(f"  - Conservative agent: threshold alto ({ConservativeAgent.__init__.__defaults__[0] if ConservativeAgent.__init__.__defaults__ else 'N/A'}), re-verifica 2-3x")
    print(f"  - Parallel agent: {4} threads, estratégias diferentes, empurrão a cada 5 rodadas")
    print(f"  - Resultado: {'consistente' if avg_imp > 0 else 'não consistente'} com relato Anthropic")

    return results


if __name__ == "__main__":
    run_h5_experiment()