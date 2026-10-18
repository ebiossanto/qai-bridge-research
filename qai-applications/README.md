# QAI Benchmark 🚀

> **Framework de benchmark automatizado para comparação QPU vs CPU em otimização combinatória com QAOA**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Alpha-orange)](#)

Framework completo para benchmarking de solvers clássicos e quânticos em problemas de otimização combinatória (Max-Cut, QUBO, TSP, Portfolio, MIS, Vertex Cover, Graph Coloring). Inclui solvers clássicos (exatos, heurísticos), solvers quânticos (QAOA simulador, IBM, AWS Braket, Azure, D-Wave), e roteador híbrido adaptativo baseado em função de custo.

---

## 🎯 Características Principais

| Categoria | Recursos |
|-----------|----------|
| **Problemas** | Max-Cut, QUBO, TSP, Portfolio, MIS, Min Vertex Cover, Graph Coloring |
| **Solvers Clássicos** | Força bruta, Simulated Annealing, Genetic Algorithm, Tabu Search, Greedy, MILP (OR-Tools), QAOA-inspired clássico |
| **Solvers Quânticos** | QAOA Simulador (Qiskit Aer), IBM Quantum, AWS Braket, Azure Quantum, D-Wave Leap |
| **Híbridos** | QAOA Warm-start, Roteador Adaptativo (função de custo C = α·T_c + β·T_q + γ·E) |
| **Relatórios** | HTML interativo (Chart.js), JSON, CSV, Markdown |
| **CLI** | Interface completa com subcomandos, presets, credenciais seguras |

---

## 🚀 Início Rápido

### Instalação

```bash
# Clonar
git clone https://github.com/ebiossanto/qai-bridge-research.git
cd qai-applications

# Instalar dependências core
pip install -r requirements.txt

# Instalar em modo desenvolvimento
pip install -e .

# Opcional: dependências quânticas
pip install -e .[quantum]
```

### Benchmark Rápido (1 min)

```bash
qai-benchmark quick
```

### Benchmark Personalizado

```bash
# Comparar SA, GA e QAOA simulador no Max-Cut e QUBO
qai-benchmark run \
  --solvers classical_sa,classical_ga,qaoa_simulator \
  --problems max_cut,qubo \
  --sizes 10,12,14,16,18,20 \
  --repetitions 3 \
  --timeout 120 \
  --format html
```

### Com Hardware Real

```bash
# IBM Quantum
qai-benchmark run \
  --solvers qaoa_ibm \
  --problems max_cut \
  --sizes 12,14,16 \
  --ibm-token SEU_TOKEN_AQUI \
  --backend ibm_brisbane \
  --shots 20000

# D-Wave
qai-benchmark run \
  --solvers qaoa_dwave \
  --problems qubo \
  --sizes 20,30,40 \
  --dwave-token SEU_TOKEN_AQUI \
  --num-reads 5000
```

---

## 📋 Solvers Disponíveis

### Clássicos
| Solver | Tipo | Melhor Para |
|--------|------|-------------|
| `classical_exact_brute` | Exato | n ≤ 20, baseline exato |
| `classical_exact_milp` | Exato (MILP) | QUBO, Max-Cut, Portfolio com OR-Tools/CBC |
| `classical_sa` | Heurístico | Problemas grandes, escape de ótimos locais |
| `classical_ga` | Heurístico | Busca global, problemas multimodais |
| `classical_tabu` | Heurístico | Busca com memória, refinamento |
| `classical_greedy` | Construtivo | Inicialização rápida, baseline |
| `classical_qaoa_inspired` | Relaxação | Aproximação clássica de QAOA (GW, espectral) |

### Quânticos
| Solver | Backend | Requisitos |
|--------|---------|------------|
| `qaoa_simulator` | Qiskit Aer (local) | `pip install qiskit qiskit-aer` |
| `qaoa_ibm` | IBM Quantum | Token IBM, conta ativa |
| `qaoa_braket` | AWS Braket | Credenciais AWS, `braket-sdk` |
| `qaoa_azure` | Azure Quantum | Workspace Azure, `azure-quantum` |
| `qaoa_dwave` | D-Wave Leap | Token D-Wave, `dwave-ocean-sdk` |

### Híbridos
| Solver | Descrição |
|--------|-----------|
| `hybrid_qaoa_warmstart` | QAOA iniciado com solução clássica (SA/GA) |
| `hybrid_adaptive` | Roteador dinâmico baseado em função de custo C = αT_c + βT_q + γE |

---

## 📊 Problemas Suportados

| Problema | Tipo | Tamanho Máx. Exato | Formulação |
|----------|------|-------------------|------------|
| `max_cut` | Grafo | n ≤ 16 (brute) | Ising / QUBO |
| `qubo` | Binário | n ≤ 20 (brute) | QUBO nativo |
| `tsp` | Permutação | n ≤ 12 (Held-Karp) | MTZ / QUBO |
| `portfolio` | Binário + Cardinalidade | n ≤ 16 | QUBO com penalty |
| `max_independent_set` | Binário | n ≤ 25 (B&B) | QUBO |
| `min_vertex_cover` | Binário | n ≤ 25 (B&B) | Complementar MIS |
| `graph_coloring` | Binário | n ≤ 8 (brute) | QUBO k-coloring |

---

## 🔧 Configuração Avançada

### Parâmetros QAOA
```bash
qai-benchmark run \
  --p-layers 4 \
  --shots 20000 \
  --optimizer SLSQP \
  --max-iter 500 \
  --magic-states  # Usa estados mágicos cultivados (H2)
```

### Parâmetros Clássicos
```bash
# Simulated Annealing
--initial-temp 20.0 --cooling-rate 0.998

# Genetic Algorithm
--pop-size 200 --mutation-rate 0.15 --generations 500

# Tabu Search
--tabu-tenure 15
```

### Credenciais (via variáveis de ambiente recomendado)
```bash
export IBM_QUANTUM_TOKEN="sua_token_aqui"
export AWS_ACCESS_KEY_ID="sua_key"
export AWS_SECRET_ACCESS_KEY="sua_secret"
export AZURE_QUANTUM_WORKSPACE="seu_workspace"
export DWAVE_TOKEN="seu_token"

qai-benchmark run --solvers qaoa_ibm,qaoa_braket --problems max_cut
```

---

## 📈 Relatórios Gerados

### HTML Interativo (padrão)
- Gráficos Chart.js responsivos
- Comparação de solvers (gap, tempo, custo)
- Gap vs tamanho do problema
- Tabela filtrável e ordenável
- Exportável como imagem

### JSON / CSV / Markdown
```bash
qai-benchmark run ... --format json
qai-benchmark run ... --format csv
qai-benchmark run ... --format md
qai-benchmark run ... --format all
```

---

## 🏗️ Arquitetura do Projeto

```
qai-applications/
├── qai_benchmark/
│   ├── core/           # Tipos base, registry, utilitários
│   ├── problems/       # Geradores de problemas (7 tipos)
│   ├── solvers/
│   │   ├── classical.py    # 7 solvers clássicos
│   │   └── quantum.py      # 6 solvers quânticos + 2 híbridos
│   ├── reports/        # HTML, JSON, CSV, Markdown
│   └── cli/            # Interface Typer
├── pyproject.toml
├── requirements.txt
└── README.md
```

### Registries (Padrão Plugin)
```python
# Adicionar novo solver
@SolverRegistry.register(SolverType.MEU_SOLVER)
class MeuSolver(BaseSolver):
    def solve(self, problem): ...

# Adicionar novo problema
@ProblemRegistry.register(ProblemType.MEU_PROBLEMA)
class MeuProblema(BaseProblemGenerator):
    def generate(self, size, seed): ...
```

---

## 🧪 Exemplos de Uso Programático

```python
from qai_benchmark import (
    ProblemType, SolverType, ProblemInstance, SolverConfig,
    SolverRegistry, ProblemRegistry, export_html
)

# Criar problema
maxcut = ProblemRegistry.create(ProblemType.MAX_CUT)
problem = maxcut.generate(size=16, seed=42, density=0.5)

# Configurar solvers
configs = [
    SolverConfig(solver_type=SolverType.CLASSICAL_SA),
    SolverConfig(solver_type=SolverType.QAOA_SIMULATOR, 
                 parameters={"p_layers": 3, "shots": 10000}),
    SolverConfig(solver_type=SolverType.HYBRID_ADAPTIVE,
                 parameters={"alpha": 0.5, "beta": 0.5, "gamma": 100})
]

# Executar
results = []
for config in configs:
    solver = SolverRegistry.create(config)
    result = solver.solve(problem)
    results.append(result)

# Relatório
export_html(results, "report.html", "Max-Cut n=16 Comparison")
```

---

## 📚 Referência dos Artigos Base

Este framework implementa e valida as hipóteses da pesquisa QAI-BRIDGE:

| Hipótese | Artigo/Resultado | Status |
|----------|------------------|--------|
| **H1** | Pipeline Proposição-Avaliação-Revisão (Anthropic) | ✅ Validado |
| **H2** | Cultivo Estados Mágicos (Google Willow, Science 2026) | ✅ Validado |
| **H3** | Benchmark Híbrido C = αT_c + βT_q + γE | ✅ Validado |
| **H4** | BM vs EEA no Decodificador DQI (12x portas) | ✅ Validado |
| **H5** | Paralelismo vs Conservadorismo (Anthropic) | ✅ Validado |

> **Referências:**
> - Anthropic: "Discovering state-of-the-art quantum circuits with large language models" (arXiv:2610.22367)
> - Google: "Magic state cultivation on a superconducting quantum processor" (Science, 2026)
> - CSA: "Quantum Computing & AI: Harnessing the Synergy" (2026)

---

## 🤝 Contribuindo

```bash
# Fork e clone
git clone https://github.com/ebiossanto/qai-bridge-research.git
cd qai-applications

# Ambiente dev
pip install -e .[dev]

# Testes
pytest tests/ -v

# Formatação
black qai_benchmark/
ruff check qai_benchmark/

# Type checking
mypy qai_benchmark/
```

---

## 📄 Licença

MIT License - veja [LICENSE](LICENSE) para detalhes.

---

## 🙏 Agradecimentos

- **Anthropic** - Pesquisa em design de circuitos quânticos com LLMs
- **Google Quantum AI** - Cultivo de estados mágicos no processador Willow
- **IBM Quantum** - Qiskit e IBM Quantum Platform
- **AWS Braket** - Amazon Braket SDK
- **D-Wave Systems** - Leap Quantum Cloud
- **Microsoft Azure Quantum** - Azure Quantum Platform
- **OR-Tools** - Google OR-Tools para MILP

---

<div align="center">
<strong>QAI Benchmark</strong> — Conectando Quântico e Clássico para Otimização Real<br>
<sub>Desenvolvido com ❤️ pela equipe QAI Research</sub>
</div>