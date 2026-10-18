# Hipóteses Testáveis — Mecanismo QAI-BRIDGE

**Gerado por:** fome-ideador (agente local)  
**Data:** 18/10/2026  
**Base:** `docs/research/01-sintese-bibliografica-quantico-ia.md` + `PESQUISA_QUANTICA_IA_ORGANIZACAO.md`  
**Projeto:** Mecanismo de uso de computadores quânticos com IA

---

## HIPÓTESE 1 — Loop Proposição-Avaliação-Revisão com Avaliador Independente

**Formulação falsiável:**
Um loop automatizado onde um modelo de linguagem propõe circuitos quânticos em Python, um avaliador independente (simulador quântico) pontua por qubits × portas, e o modelo itera sem intervenção humana, produzirá circuitos para inversão modular (div steps) com pelo menos **50% menos portas lógicas** do que o design de referência clássico em corpos primos de 4 a 8 bits, mantendo corretude 100% verificada.

**Variáveis e sinal previsto:**
- Independente: número de iterações do loop (1, 5, 10, 20)
- Dependente: contagem de portas lógicas do circuito final, fidelidade de corretude
- Sinal previsto: decréscimo monotônico de portas com aumento de iterações, até saturação

**Previsões quantitativas:**
- Baseline (design humano publicado): ~100 portas Toffoli para div steps de 8 bits (estimativa da literatura Anthropic)
- Alvo após 10 iterações: ≤ 50 portas Toffoli (redução ≥ 50%)
- Alvo após 20 iterações: ≤ 30 portas Toffoli (redução ≥ 70%)
- Corretude: 100% em todos os casos de teste (valores conhecidos de inversão modular)

**Experimento/código para testar:**
Simulação em Python puro (sem numpy/scipy):
1. Implementar avaliador independente que recebe código Python (circuito quântico), simula com Qiskit Aer, verifica corretude contra valores conhecidos de inversão modular em corpos primos pequenos (p = 7, 11, 13, 17), e retorna score = qubits × portas
2. Implementar proponente: modelo de linguagem (ou simulação de proponente com templates) que gera circuito Python a partir de especificação em linguagem natural
3. Executar loop: proponente → avaliador → revisão → proponente, por até 20 iterações
4. Métrica de aceitação: circuito final com corretude 100% e portas ≤ 50% do baseline

**Esforço estimado:** 1 semana (implementação + execução)
**Riscos:** Modelo de linguagem pode não estar disponível localmente; simulação de proponente pode não capturar comportamento real de LLM
**Conexão:** Ataca diretamente a lacuna de validação independente (Eixo B, item 1) e valida o loop Anthropic proposto no vídeo.

---

## HIPÓTESE 2 — Cultivo de Estados Mágicos como Pré-processamento para QML

**Formulação falsiável:**
Usar estados mágicos cultivados (técnica Google/Willow, redução de ~40x nos erros) como estados iniciais de circuitos quânticos variacionais para classificação (VQC) reduzirá a taxa de erro de classificação em pelo menos 30% comparado a estados iniciais não cultivados, em datasets de classificação binária com 4-8 features, executados em simulador com ruido realista (p = 0.001).

**Variáveis e sinal previsto:**
- Independente: uso de estado mágico cultivado vs não cultivado como estado inicial
- Dependente: taxa de erro de classificação, fidelidade do estado quântico
- Sinal previsto: estado cultivado → menor taxa de erro

**Previsões quantitativas:**
- Taxa de erro sem cultivo (baseline): ~15% (estimativa para p=0.001, 8 qubits)
- Taxa de erro com cultivo: ≤ 10.5% (redução ≥ 30%)
- Fidelidade do estado mágico: ≥ 0.9999 (referência Google Willow)

**Experimento/código para testar:**
Simulação em Python puro:
1. Implementar circuito VQC simples (2 camadas, rotações RX/RY/RZ + CNOTs) para classificação binária
2. Implementar dois estados iniciais: |0⟩^⊗n (baseline) e estado mágico cultivado simulado (com ruído injetado e medição de síndrome)
3. Executar em simulador com ruído depolarizante (p = 0.001, 0.005, 0.01)
4. Comparar acurácia de classificação em 1000 execuções Monte Carlo

**Esforço estimado:** 1 semana
**Riscos:** Simulação de cultivo de estados mágicos em Python puro pode ser computacionalmente cara para > 8 qubits
**Conexão:** Conecta o avanço do Google (cultivo de estados mágicos) com QML (Eixo C, cruzamento 5) e endereça a lacuna de correção de erros (Eixo B, item 2)

---

## HIPÓTESE 3 — Benchmark Híbrido Quântico-Clássico para QAI

**Formulação falsiável:**
Existe uma função de custo híbrida C = α·T_clássico + β·T_quântico + γ·E_erro, onde T é tempo de execução e E é taxa de erro, tal que para problemas de otimização combinatória com n variáveis (n = 4 a 12), o ponto ótimo de roteamento (quais sub-tarefas vão para QPU vs CPU) minimiza C e é previsível a partir de n sozinho, sem necessidade de execução de prova.

**Variáveis e sinal previsto:**
- Independente: n (número de variáveis do problema de otimização)
- Dependente: valor ótimo de α, β, γ que minimiza C; custo total C_min
- Sinal previsto: α, β, γ convergem para valores estáveis à medida que n cresce

**Previsões quantitativas:**
- Para n ≤ 6: CPU clássica é ótima (α ≈ 1, β ≈ 0)
- Para 7 ≤ n ≤ 10: híbrido é ótimo (0.3 ≤ α ≤ 0.7, 0.3 ≤ β ≤ 0.7)
- Para n ≥ 11: QPU é ótima (β ≈ 1, α ≈ 0) — se hardware ideal
- γ (peso do erro) aumenta com n devido à decoerência

**Experimento/código para testar:**
Simulação em Python puro:
1. Implementar problema de otimização combinatória (ex: Max-Cut ou TSP pequeno) com n = 4 a 12
2. Implementar solução clássica (força bruta) e solução quântica simulada (QAOA simplificado)
3. Medir T_clássico, T_quântico, E_erro para cada n
4. Ajustar α, β, γ por regressão para minimizar C
5. Verificar se os parâmetros ótimos são previsíveis por n

**Esforço estimado:** 1-2 semanas
**Riscos:** Suposição de que parâmetros são previsíveis por n pode falhar devido à natureza não linear do problema
**Conexão:** Endereça a lacuna de benchmarks padronizados (Eixo B, item 3) e arquiteturas híbridas (Eixo C, item 5)

---

## HIPÓTESE 4 — Decodificação DQI com Berlekamp-Massey vs Euclidiano Estendido

**Formulação falsiável:**
Substituir o algoritmo euclidiano estendido pelo algoritmo de Berlekamp-Massey no decodificador Reich-Solomon de circuitos quânticos de interferometria de decodificação (DQI) reduzirá o número de portas lógicas em pelo menos 10x para circuitos com 35 rodadas de decodificação, mantendo corretude equivalente, como demonstrado na simulação de 403 milhões de execuções da Anthropic.

**Variáveis e sinal previsto:**
- Independente: algoritmo de decodificação (euclidiano estendido vs Berlekamp-Massey)
- Dependente: número de portas lógicas, corretude
- Sinal previsto: Berlekamp-Massey → menos portas, mesma corretude

**Previsões quantitativas:**
- Euclidiano estendido: ~N portas (baseline, N a ser medido na simulação)
- Berlekamp-Massey: ≤ 0.1·N portas (redução ≥ 10x)
- Memória: BM requer armazenamento de dados temporários para rebobinar (trade-off identificado no vídeo)

**Experimento/código para testar:**
Simulação em Python puro:
1. Implementar decodificador Reich-Solomon simplificado para 35 rodadas
2. Implementar ambas as versões de decodificação (euclidiano estendido, Berlekamp-Massey)
3. Contar operações lógicas equivalentes (portas) em cada versão
4. Verificar corretude em casos de teste conhecidos

**Esforço estimado:** 3-5 dias
**Riscos:** Implementação simplificada pode não capturar complexidade total do circuito quântico real
**Conexão:** Reproduz diretamente o resultado DQI da Anthropic (vídeo, 5:00-6:45) e valida o método proposição-avaliação

---

## HIPÓTESE 5 — Conservadorismo do Modelo de IA como Limitador de Busca

**Formulação falsiável:**
Um modelo de linguagem configurado para ser excessivamente conservador (duvidando de ganhos bem fundamentados, checando designs 2-3 vezes) convergirá para soluções sub-ótimas comparado a uma configuração com paralelismo de abordagens (múltiplas abordagens qualitativamente diferentes executadas simultaneamente), em tarefas de design de circuitos quânticos.

**Variáveis e sinal previsto:**
- Independente: estratégia de busca (conservador único vs paralelo múltiplo)
- Dependente: melhor score (qubits × portas) encontrado, diversidade de designs explorados
- Sinal previsto: paralelo → melhor score e maior diversidade

**Previsões quantitativas:**
- Conservador único: score médio 30% pior que paralelo
- Paralelo (4 abordagens): score médio 30% melhor, diversidade 2-3x maior
- Tempo de computação: paralelo consome 2-4x mais recursos

**Experimento/código para testar:**
Simulação em Python puro:
1. Definir espaço de busca de circuitos quânticos para uma tarefa simples (ex: div steps de 4 bits)
2. Implementar proponente conservador (checa múltiplas vezes, aceita apenas melhorias garantidas)
3. Implementar proponente paralelo (4 abordagens diferentes simultâneas)
4. Executar ambas por orçamento equivalente de avaliações (ex: 200 avaliações cada)
5. Comparar melhor score encontrado

**Esforço estimado:** 3-5 dias
**Riscos:** Simulação de comportamento de LLM pode não refletir realidade
**Conexão:** Valida a limitação declarada da Anthropic (vídeo, 8:27-8:59) e o truco do paralelismo como solução

---

## ROADMAP DE EXPERIMENTOS (ORDENADO POR CUSTO DECREScente DE INFORMAÇÃO)

| Ordem | Hipótese | Esforço | Por que primeiro |
|-------|----------|---------|------------------|
| 1 | H4 — Decodificação DQI BM vs Euclidiano | 3-5 dias | Mais barato, valida diretamente resultado do vídeo |
| 2 | H5 — Conservadorismo vs Paralelismo | 3-5 dias | Baixo custo, valida método Anthropic |
| 3 | H1 — Loop Proposição-Avaliação-Revisão (div steps) | 1 semana | Valida o núcleo do mecanismo proposto |
| 4 | H2 — Cultivo de estados mágicos para QML | 1 semana | Conecta Google + QML, médio custo |
| 5 | H3 — Benchmark híbrido quântico-clássico | 1-2 semanas | Mais complexo, endereça lacuna de benchmarks |

**Critério de parada:** Se H1 falhar (loop não reduz portas significativamente), revisar pressuposto de que IA pode superar designs humanos em circuitos quânticos pequenos. Se H2 falhar (cultivo não melhora QML em simulador), não prosseguir para hardware real sem revisão.

---

## CONEXÃO COM QUESTÕES DO PROGRAMA

| Hipótese | Questão do programa | Marco |
|----------|-------------------|-------|
| H1 | Q1: Pode IA projetar circuitos quânticos melhores que humanos? | Validação do loop Anthropic |
| H2 | Q2: Correção de erros quântica melhora QML? | Integração Google Willow + QML |
| H3 | Q3: Existe benchmark padronizado para QAI? | Proposta de função de custo híbrida |
| H4 | Q4: Decodificação BM reduz portas em DQI? | Reprodução do resultado Anthropic |
| H5 | Q5: Paralelismo de busca supera conservadorismo? | Validação do truco Anthropic |

---

*Documento gerado pelo agente fome-ideador. As hipóteses acima são refutáveis em princípio e devem ser testadas na ordem do roadmap antes de qualquer implementação em hardware quântico real.*
