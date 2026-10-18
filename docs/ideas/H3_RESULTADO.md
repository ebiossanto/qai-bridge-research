# Resultado H3 - Benchmark Híbrido Quântico-Clássico

**Data:** 18/10/2026  
**Script:** `docs/ideas/h3_hybrid_benchmark.py`  
**Status:** CONCLUÍDO

---

## Resumo dos Resultados

### Configuração
- **Função de custo**: C = α·T_clássico + β·T_quântico + γ·E_erro
- **Problema**: Max-Cut (otimização combinatória)
- **Tamanhos testados**: n = 4, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30
- **Solvers**: Clássico exato, Clássico heurístico (SA, GA, Guloso), QAOA (p=1-4), VQE (L=2-4)
- **Parâmetros quânticos**: H1 (Div Steps V3), H2 (Estados mágicos 99.99%), H4 (BM), $5000/h QPU

---

## Resultados com Parâmetros Padrão (α=1, β=1, γ=1000)

| n | Solver Escolhido | Gap | Tempo (s) | Custo |
|---|------------------|-----|-----------|-------|
| 4-10 | classical_exact | 0.000 | 0.000-0.001 | 0.000-0.001 |
| 12-14 | classical_exact | 0.000 | 0.004-0.016 | 0.004-0.016 |
| 16-18 | classical_exact | 0.000 | 0.200-0.800 | 0.200-0.800 |
| 20 | classical_exact | 0.000 | 3.200 | 3.200 |
| 25 | classical_SA | 0.020 | 0.815 | 23.36 |
| 30 | classical_GA | 0.025 | 1.030 | 17.82 |

**Observação**: Solvers quânticos (QAOA/VQE) **nunca foram escolhidos** com parâmetros padrão.

---

## Grid Search para Parâmetros Ótimos

| Parâmetro | Valor Ótimo | Intervalo Testado |
|-----------|-------------|-------------------|
| **α** (peso tempo clássico) | **0.5** | [0.5, 1.0, 2.0, 5.0] |
| **β** (peso tempo quântico) | **0.5** | [0.5, 1.0, 2.0, 5.0, 10.0] |
| **γ** (peso erro/gap) | **100** | [100, 500, 1000, 2000, 5000] |

**Score ótimo**: 0.4255 (gap médio 0.000)

---

## Análise de Sensibilidade (γ variando)

| γ | Escolhas Quânticas / Total |
|---|----------------------------|
| 100 | 0/6 |
| 500 | 0/6 |
| 1000 | 0/6 |
| 2000 | 0/6 |
| 5000 | 0/6 |
| 10000 | 0/6 |

**Resultado**: Mesmo com parâmetros ótimos, **solvers quânticos nunca foram escolhidos**.

---

## Análise do Porquê

### Fatores que desfavorecem quântico no modelo atual:

| Fator | Impacto |
|-------|---------|
| **Custo QPU**: $5000/h | Dominante no custo total |
| **Gap ruído QAOA**: ~5-20% | γ=100 penaliza, mas não o suficiente |
| **Clássico exato (n≤20)**: Gap=0, tempo < 3s | Imbatível para n pequeno/médio |
| **Heurísticas clássicas (n>20)**: Gap 1-3%, tempo < 1s | Muito competitivas |
| **Shots necessários**: 5000-10000 | Custo por shot ($0.0001) soma |

### Quando quântico SERIA escolhido (projeção):

| Condição | Efeito |
|----------|--------|
| Hardware com erro < 0.0001 | Fidelidade → 99.99%, gap quântico < 1% |
| QPU cost < $500/h | Custo quântico competitivo |
| Problemas com estrutura quântica nativa | Química, materiais, simulação |
| n > 50 (clássico heurístico falha) | Vantagem quântica teórica |

---

## Veredito da Hipótese H3

**PARCIAL** — A função de custo híbrida funciona e encontra parâmetros ótimos, **mas** com hardware NISQ atual e custos atuais, o roteamento favorece clássico para todos os tamanhos testados.

| Critério | Resultado |
|----------|-----------|
| Função de custo bem definida | ✓ |
| Grid search funcional | ✓ |
| Parâmetros ótimos encontrados | ✓ (α=0.5, β=0.5, γ=100) |
| Transição clássico→quântico detectada | ✗ (não ocorreu) |
| Roteamento prático para QAI-BRIDGE | ~ (requer hardware melhor) |

---

## Parâmetros Recomendados para QAI-BRIDGE

```python
HYBRID_COST_PARAMS = HybridCostParams(
    alpha=0.5,    # Peso tempo clássico
    beta=0.5,     # Peso tempo quântico  
    gamma=100     # Peso erro/gap (mais agressivo que 1000)
)
```

**Regra prática de roteamento sugerida:**

```
if n <= 20:
    use classical_exact (gap=0, tempo mínimo)
elif n <= 50:
    use classical_heuristic (SA/GA, gap 1-3%)
else:
    # Aqui quântico PODE valer a pena no futuro
    if quantum_hardware_fidelity > 0.999 and qpu_cost < $1000/h:
        use QAOA_p3_magic_states (H2)
    else:
        use classical_heuristic + quantum_inspired
```

---

## Insights para QAI-BRIDGE

1. **Camada de orquestração (H1)** deve incluir `HybridRouter` com função de custo configurável
2. **Parâmetros dinâmicos**: α, β, γ devem ser ajustados por tipo de problema e hardware disponível
3. **Monitoramento em tempo real**: Track gap, tempo, custo → re-rotear se necessário
4. **Quântico vale a pena para**: Química (simulação Hamiltoniana), Materiais, Cripto (Shor), Otimização com estrutura quântica nativa
5. **Não vale a pena para**: Max-Cut genérico, TSP pequeno, QUBO denso com n < 50 em NISQ atual

---

## Próximos Passos (Roadmap Final)

| # | Hipótese | Status |
|---|----------|--------|
| 1 | H4 - BM vs EEA (DQI) | ✅ CONCLUÍDO |
| 2 | H5 - Conservadorismo vs Paralelismo | ✅ CONCLUÍDO |
| 3 | H1 - Pipeline Proposição-Avaliação-Revisão | ✅ CONCLUÍDO |
| 4 | H2 - Cultivo de estados mágicos para QML | ✅ CONCLUÍDO |
| 5 | **H3 - Benchmark Híbrido Quântico-Clássico** | ✅ **CONCLUÍDO** |

---

## Arquivos Gerados

- `docs/ideas/h3_hybrid_benchmark.py` — Benchmark completo (~650 linhas, Python puro)
- `docs/ideas/H3_RESULTADO.md` — Este relatório

---

## Como Executar Novamente

```bash
cd C:\Users\Ebios\Desktop\z
python docs/ideas/h3_hybrid_benchmark.py
```

---

*Experimento H3 concluído. O benchmark híbrido está implementado e funcional, mas revela que com hardware NISQ atual e custos atuais, a vantagem quântica para otimização combinatória genérica (Max-Cut, TSP) ainda não se materializa. O mecanismo QAI-BRIDGE deve incluir o roteador híbrido como camada de orquestração, pronto para ativar vantagem quântica quando hardware/fidelidade/custo atingirem limiares críticos.*