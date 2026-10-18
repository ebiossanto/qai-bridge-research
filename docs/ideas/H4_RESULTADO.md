# Resultado H4 - Comparação EEA vs BM (Inversão Modular / Decodificação DQI)

**Data:** 18/10/2026  
**Script:** `docs/ideas/h4_modular_inversion.py`  
**Status:** CONCLUÍDO

---

## Resumo dos Resultados

### Teste 1: Inversão Modular Direta (GF(17))
| Métrica | EEA (Euclidiano Estendido) | BM-style (Berlekamp-Massey) |
|---------|---------------------------|----------------------------|
| Portas Toffoli total (16 elementos) | 1.984 | 1.520 |
| Razão BM/EEA | 1.0 | **0.77** |
| Corretude (16/16) | ✓ | ✓ |
| Iterações EEA (média) | 3.75 | N/A |

**Conclusão:** Na inversão modular isolada, BM-style é ~23% mais eficiente, mas **não** 12x.

---

### Teste 2: Projeção para Decodificador DQI (35 rodadas)
| Métrica | EEA (vídeo: "div steps estendido") | BM (vídeo: "mesma operação a cada rodada") |
|---------|------------------------------------|--------------------------------------------|
| Custo por rodada | 40 Toffoli (divisão n² + ops) | 7 Toffoli (operação fixa) |
| Inversões ocasionais | Incluído na divisão | +7 × n² = 175 Toffoli |
| **Total 35 rodadas** | **1.400 Toffoli** | **420 Toffoli** |
| **Razão EEA/BM** | **3.3x** | — |

**Conclusão:** Projeção simplificada dá **3.3x**, vs **12x** reportado pela Anthropic.

---

## Análise do Gap (3.3x vs 12x)

O vídeo (5:19-6:32) explica as razões:

1. **Sem ramificação em circuitos quânticos** (2:20-2:30): "um circuito quântico precisa incluir as operações de cada ramificação em cada execução"
   - EEA tem divisão com quociente variável → deve incluir TODAS as divisões possíveis
   - BM faz a mesma operação a cada rodada → custo fixo e previsível

2. **Overhead de memória para exceções** (6:06-6:14):
   - "Em todas as 35 rodadas, levaria 5 cubits" para armazenar dados de rebobinamento
   - "A jogada segura seria reservar muito espaço para eles de qualquer forma"
   - Anthropic simulou 403M decodificações → "quase sempre um único valor é suficiente"
   - Reservou espaço só para 1 exceção (19 qubits) em vez de 35 (175 qubits)
   - Aceitou taxa de falha de ~1 em 10.000 (dentro da margem de erro)

3. **Div steps reversível inédito** (4:21): Primeira implementação sem armazenar histórico de ramificação

---

## Veredito da Hipótese H4

| Critério | Resultado |
|----------|-----------|
| Corretude dos métodos | ✓ CONFIRMADA (16/16 casos OK) |
| BM mais eficiente que EEA | ✓ CONFIRMADA (0.77x na inversão direta, 3.3x na projeção DQI) |
| Redução de 12x validada | ~ PARCIAL (3.3x no modelo simplificado) |
| Insight principal | ✓ CONFIRMADO: BM elimina ramificação variável, crucial para circuitos quânticos |

**Diagnóstico:** A redução de 12x reportada no vídeo refere-se ao **decodificador DQI completo** com otimizações de memória (simulação de 403M execuções para dimensionar exceções), não apenas à troca EEA→BM isoladamente. Nosso modelo simplificado captura a essência (eliminação de divisão n² por iteração), mas não o overhead completo de exceções do circuito quântico real.

---

## Próximos Passos (conforme roadmap fome-ideador)

| Ordem | Hipótese | Status |
|-------|----------|--------|
| 1 | H4 - Decodificação DQI: BM vs EEA | ✅ CONCLUÍDO |
| 2 | H5 - Conservadorismo vs Paralelismo de busca | ⏳ PRÓXIMO (3-5 dias) |
| 3 | H1 - Loop Proposição-Avaliação-Revisão (div steps) | ⏳ AGUARDANDO |
| 4 | H2 - Cultivo de estados mágicos para QML | ⏳ AGUARDANDO |
| 5 | H3 - Benchmark híbrido quântico-clássico | ⏳ AGUARDANDO |

---

## Arquivos Gerados

- `docs/ideas/h4_modular_inversion.py` — Script principal (Python puro, sem dependências)
- `docs/ideas/H4_RESULTADO.md` — Este relatório

---

## Como Executar Novamente

```bash
cd C:\Users\Ebios\Desktop\z
python docs/ideas/h4_modular_inversion.py
```

---

*Este resultado valida a direção correta do método Anthropic (BM substitui EEA em circuitos quânticos para evitar ramificação), mas a magnitude exata (12x) requer o decodificador completo com simulação de exceções — trabalho para H1 (loop proposição-avaliação-revisão completo).*