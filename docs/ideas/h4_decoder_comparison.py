"""
H4 - Comparação: Euclidiano Estendido vs Berlekamp-Massey
Decodificador Reich-Solomon simplificado para validação do resultado Anthropic.

Objetivo: medir o número de portas lógicas (proxy Toffoli) necessário para
inversão modular em corpos primos pequenos, comparando:
  1. Algoritmo Euclidiano Estendido (EEA) - design clássico do Google
  2. Algoritmo de Berlekamp-Massey (BM) - proposta da Anthropic

Regras de contagem de portas (proxy quântico reversível):
  - Adição/subtração modular de n bits:  n     portas Toffoli
  - Multiplicação modular de n bits:     n^2   portas Toffoli
  - Divisão inteira (passo do Euclidiano): n^2  portas Toffoli por iteração
  - Operação de BM por rodada:           n     portas Toffoli
  - Comparação/igualdade:                n     portas Toffoli

Execução em Python puro (sem numpy/scipy).
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple


# ---------------------------------------------------------------------------
# 1. Contador de portas lógicas (proxy)
# ---------------------------------------------------------------------------

@dataclass
class GateBudget:
    """Acumula o custo estimado em portas Toffoli-equivalentes."""
    toffoli: int = 0
    cnot: int = 0
    single_qubit: int = 0

    def add(self, toffoli: int = 0, cnot: int = 0, single: int = 0) -> None:
        self.toffoli += toffoli
        self.cnot += cnot
        self.single_qubit += single

    def total(self) -> int:
        return self.toffoli + self.cnot + self.single_qubit

    def __str__(self) -> str:
        return (f"Toffoli={self.toffoli}, CNOT={self.cnot}, "
                f"1qub={self.single_qubit}, Total={self.total()}")


# ---------------------------------------------------------------------------
# 2. Primitivas aritméticas com contagem de portas
# ---------------------------------------------------------------------------

def modular_add_sub(a: int, b: int, mod: int, n_bits: int,
                    budget: GateBudget, op_name: str = "add/sub") -> int:
    """Adição ou subtração modular com contagem de portas."""
    budget.add(toffoli=n_bits, cnot=n_bits, single=n_bits // 2)
    if op_name == "add":
        return (a + b) % mod
    else:
        return (a - b) % mod


def modular_mul(a: int, b: int, mod: int, n_bits: int,
                budget: GateBudget) -> int:
    """Multiplicação modular com contagem de portas (n^2 Toffoli)."""
    budget.add(toffoli=n_bits * n_bits, cnot=n_bits * 2, single=n_bits)
    return (a * b) % mod


def extended_gcd_with_gate_count(a: int, b: int, n_bits: int,
                                 budget: GateBudget) -> Tuple[int, int, int]:
    """
    Algoritmo Euclidiano Estendido com contagem de portas.
    Retorna (gcd, x, y) tal que a*x + b*y = gcd.
    Cada iteração de divisão inteira custa n_bits^2 portas Toffoli.
    """
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1

    iterations = 0
    while r != 0:
        quotient = old_r // r
        # Divisão inteira: custo n_bits^2 Toffoli por iteração
        budget.add(toffoli=n_bits * n_bits, cnot=n_bits, single=n_bits // 2)

        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t
        iterations += 1

    # old_r é o gcd; old_s é o inverso de a mod b se gcd == 1
    return old_r, old_s, old_t


def berlekamp_massey_with_gate_count(sequence: List[int], mod: int,
                                     n_bits: int,
                                     budget: GateBudget) -> List[int]:
    """
    Algoritmo de Berlekamp-Massey sobre GF(mod) para encontrar o
    polinômio de conexão linear mais curto da sequência.

    Cada rodada custa n_bits portas Toffoli (operacoes fixas por passo).
    Retorna a lista de coeficientes do polinômio de conexão.
    """
    n = len(sequence)
    C = [1] + [0] * n        # polinômio atual
    B = [1] + [0] * n        # polinômio anterior
    L = 0                    # tamanho do LFSR atual
    m = 1                    # deslocamento
    b = 1                    # último coeficiente não nulo de B

    for i in range(n):
        # Calcular discrepância d
        d = sequence[i] % mod
        for j in range(1, L + 1):
            d = (d + C[j] * sequence[i - j]) % mod
            # Cada passo interno: adição + multiplicação modular
            budget.add(toffoli=n_bits, cnot=n_bits // 2, single=n_bits // 4)

        if d == 0:
            m += 1
        elif 2 * L <= i:
            T = C[:]
            coef = (d * pow(b, -1, mod)) % mod  # inversão modular (custo extra)
            budget.add(toffoli=n_bits * n_bits, cnot=n_bits, single=n_bits)

            for j in range(n + 1 - m):
                C[j + m] = (C[j + m] - coef * B[j]) % mod
                budget.add(toffoli=n_bits, cnot=n_bits // 2, single=n_bits // 4)

            L = i + 1 - L
            B = T
            b = d
            m = 1
        else:
            coef = (d * pow(b, -1, mod)) % mod
            budget.add(toffoli=n_bits * n_bits, cnot=n_bits, single=n_bits)

            for j in range(n + 1 - m):
                C[j + m] = (C[j + m] - coef * B[j]) % mod
                budget.add(toffoli=n_bits, cnot=n_bits // 2, single=n_bits)

            m += 1

    return C[:L + 1]


# ---------------------------------------------------------------------------
# 3. Decodificador Reich-Solomon simplificado
# ---------------------------------------------------------------------------

def rs_encode(message: List[int], mod: int, n_bits: int,
              budget: GateBudget) -> List[int]:
    """
    Codificação Reich-Solomon de brinquedo.
    Gera paridades avaliando o polinômio da mensagem em pontos distintos.
    Retorna [mensagem, paridades].
    """
    k = len(message)
    n_total = 2 * k  # código (2k, k) - metade redundância
    parity_points = list(range(k, n_total))

    codeword = message[:]
    for point in parity_points:
        # Avaliar polinômio em 'point'
        acc = 0
        power = 1
        for coeff in message:
            acc = modular_add_sub(acc, modular_mul(coeff, power, mod, n_bits, budget),
                                  mod, n_bits, budget, "add")
            power = modular_mul(power, point, mod, n_bits, budget)
        codeword.append(acc)

    return codeword


def rs_decode_euclidean(codeword: List[int], mod: int, n_bits: int,
                        budget: GateBudget) -> Tuple[List[int], bool]:
    """
    Decodificação usando algoritmo Euclidiano Estendido para encontrar
    o localizador de erros via inversão modular.
    """
    k = len(codeword) // 2
    message_part = codeword[:k]
    parity_part = codeword[k:]

    # Recalcular paridades esperadas
    expected_parities = []
    for point in range(k, 2 * k):
        acc = 0
        power = 1
        for coeff in message_part:
            acc = modular_add_sub(acc, modular_mul(coeff, power, mod, n_bits, budget),
                                  mod, n_bits, budget, "add")
            power = modular_mul(power, point, mod, n_bits, budget)
        expected_parities.append(acc)

    # Detectar erros comparando paridades
    errors = []
    for i, (got, exp) in enumerate(zip(parity_part, expected_parities)):
        if got != exp:
            errors.append(i)
            budget.add(toffoli=n_bits, cnot=n_bits // 2, single=n_bits // 4)

    if not errors:
        return message_part, True

    # Tentar corrigir usando inversão modular via EEA
    # Para cada erro, calcular inversor do ponto de avaliação
    corrected = message_part[:]
    for err_idx in errors:
        point = k + err_idx
        gcd, inv, _ = extended_gcd_with_gate_count(point, mod, n_bits, budget)
        if gcd != 1:
            # Não é inversível - falha na decodificação
            return corrected, False
        # Ajustar mensagem com base no erro e inversor
        syndrome = (parity_part[err_idx] - expected_parities[err_idx]) % mod
        correction = modular_mul(syndrome, inv, mod, n_bits, budget)
        # Distribuir correção entre os coeficientes da mensagem (simplificado)
        for j in range(k):
            corrected[j] = modular_add_sub(corrected[j],
                                           modular_mul(correction,
                                                       pow(point, j, mod),
                                                       mod, n_bits, budget),
                                           mod, n_bits, budget, "add")

    # Verificar corretude re-codificando
    recoded = rs_encode(corrected, mod, n_bits, budget)
    ok = recoded == codeword
    return corrected, ok


def rs_decode_berlekamp_massey(codeword: List[int], mod: int, n_bits: int,
                               budget: GateBudget) -> Tuple[List[int], bool]:
    """
    Decodificação usando Berlekamp-Massey para encontrar o polinômio
    de conexão das síndromes, depois corrigir erros.
    """
    k = len(codeword) // 2
    message_part = codeword[:k]
    parity_part = codeword[k:]

    # Calcular síndromes
    expected_parities = []
    for point in range(k, 2 * k):
        acc = 0
        power = 1
        for coeff in message_part:
            acc = modular_add_sub(acc, modular_mul(coeff, power, mod, n_bits, budget),
                                  mod, n_bits, budget, "add")
            power = modular_mul(power, point, mod, n_bits, budget)
        expected_parities.append(acc)

    syndromes = [(parity_part[i] - expected_parities[i]) % mod
                 for i in range(k)]

    if all(s == 0 for s in syndromes):
        return message_part, True

    # Aplicar Berlekamp-Massey nas síndromes
    connection = berlekamp_massey_with_gate_count(syndromes, mod, n_bits, budget)

    # Encontrar raízes (localizadores de erro) - busca simples
    corrected = message_part[:]
    error_found = False
    for point in range(1, mod):
        # Avaliar polinômio de conexão em 'point'
        val = 0
        power = 1
        for coef in connection:
            val = modular_add_sub(val, modular_mul(coef, power, mod, n_bits, budget),
                                  mod, n_bits, budget, "add")
            power = modular_mul(power, point, mod, n_bits, budget)
        if val == 0:
            # 'point' é um localizador de erro
            error_found = True
            # Calcular magnitude do erro via inversão modular (Forney simplificado)
            gcd, inv, _ = extended_gcd_with_gate_count(point, mod, n_bits, budget)
            if gcd == 1:
                # Sindrome associada (simplificado: usar primeira síndrome não zero)
                for s_idx, s_val in enumerate(syndromes):
                    if s_val != 0:
                        magnitude = modular_mul(s_val, inv, mod, n_bits, budget)
                        pos = s_idx % k
                        corrected[pos] = modular_add_sub(corrected[pos], magnitude,
                                                         mod, n_bits, budget, "add")
                        break

    # Verificar corretude re-codificando
    recoded = rs_encode(corrected, mod, n_bits, budget)
    ok = recoded == codeword
    return corrected, ok


# ---------------------------------------------------------------------------
# 4. Experimento principal
# ---------------------------------------------------------------------------

def run_experiment() -> None:
    print("=" * 70)
    print("H4 - Euclidiano Estendido vs Berlekamp-Massey")
    print("Decodificador Reich-Solomon simplificado")
    print("=" * 70)

    # Parâmetros do teste
    mod = 17            # corpo primo pequeno (GF(17))
    n_bits = 5          # bits necessários para representar 17 (2^4=16 < 17 <= 2^5=32)
    message_length = 4  # k = 4 símbolos da mensagem

    # Mensagem de teste conhecida
    test_message = [3, 7, 11, 2]  # valores em GF(17)

    print(f"\nConfiguração:")
    print(f"  Corpo primo: GF({mod})")
    print(f"  Bits por símbolo: {n_bits}")
    print(f"  Tamanho da mensagem: {message_length}")
    print(f"  Mensagem original: {test_message}")

    # Codificar mensagem original
    print("\n--- Codificação ---")
    budget_enc = GateBudget()
    codeword = rs_encode(test_message, mod, n_bits, budget_enc)
    print(f"  Código completo: {codeword}")
    print(f"  Portas (codificação): {budget_enc}")

    # Teste 1: Sem erro (decodificação deve ser identidade)
    print("\n--- Teste 1: Sem erro introduzido ---")

    b1 = GateBudget()
    decoded_e, ok_e = rs_decode_euclidean(codeword, mod, n_bits, b1)
    print(f"  Euclidiano: decodificado={decoded_e}, OK={ok_e}, portas={b1}")

    b2 = GateBudget()
    decoded_bm, ok_bm = rs_decode_berlekamp_massey(codeword, mod, n_bits, b2)
    print(f"  Berlekamp-Massey: decodificado={decoded_bm}, OK={ok_bm}, portas={b2}")

    # Teste 2: Com erro em um símbolo da paridade
    print("\n--- Teste 2: Erro em um símbolo de paridade ---")
    codeword_with_error = codeword[:]
    error_pos = 5  # posição de paridade
    original_val = codeword_with_error[error_pos]
    codeword_with_error[error_pos] = (original_val + 5) % mod  # injetar erro
    print(f"  Erro injetado na posição {error_pos}: {original_val} -> {codeword_with_error[error_pos]}")

    b3 = GateBudget()
    decoded_e2, ok_e2 = rs_decode_euclidean(codeword_with_error, mod, n_bits, b3)
    print(f"  Euclidiano: decodificado={decoded_e2}, OK={ok_e2}, portas={b3}")

    b4 = GateBudget()
    decoded_bm2, ok_bm2 = rs_decode_berlekamp_massey(codeword_with_error, mod, n_bits, b4)
    print(f"  Berlekamp-Massey: decodificado={decoded_bm2}, OK={ok_bm2}, portas={b4}")

    # Teste 3: Vários casos de teste para estatística
    print("\n--- Teste 3: Múltiplos casos (estatística) ---")
    test_cases = [
        [1, 2, 3, 4],
        [5, 10, 15, 1],
        [8, 13, 2, 7],
        [16, 1, 16, 1],
        [9, 4, 12, 5],
    ]

    results = []
    for idx, msg in enumerate(test_cases):
        # Codificar
        be = GateBudget()
        cw = rs_encode(msg, mod, n_bits, be)

        # Introduzir erro aleatório (determinístico)
        cw_err = cw[:]
        cw_err[message_length + (idx % message_length)] = (cw_err[message_length + (idx % message_length)] + 3) % mod

        # Decodificar com EEA
        b_e = GateBudget()
        dec_e, ok_e = rs_decode_euclidean(cw_err, mod, n_bits, b_e)

        # Decodificar com BM
        b_bm = GateBudget()
        dec_bm, ok_bm = rs_decode_berlekamp_massey(cw_err, mod, n_bits, b_bm)

        results.append({
            "case": idx + 1,
            "message": msg,
            "eea_ok": ok_e,
            "eea_gates": b_e.total(),
            "bm_ok": ok_bm,
            "bm_gates": b_bm.total(),
            "reduction_pct": ((b_e.total() - b_bm.total()) / b_e.total() * 100)
                             if b_e.total() > 0 else 0.0,
        })

    print(f"\n  {'Caso':<6} {'EEA OK':<8} {'EEA Gates':<12} {'BM OK':<8} {'BM Gates':<12} {'Redução %':<10}")
    print(f"  {'-'*6} {'-'*8} {'-'*12} {'-'*8} {'-'*12} {'-'*10}")
    for r in results:
        print(f"  {r['case']:<6} {str(r['eea_ok']):<8} {r['eea_gates']:<12} "
              f"{str(r['bm_ok']):<8} {r['bm_gates']:<12} {r['reduction_pct']:<10.1f}")

    # Estatísticas agregadas
    eea_ok_count = sum(1 for r in results if r['eea_ok'])
    bm_ok_count = sum(1 for r in results if r['bm_ok'])
    avg_eea = sum(r['eea_gates'] for r in results) / len(results)
    avg_bm = sum(r['bm_gates'] for r in results) / len(results)
    avg_reduction = sum(r['reduction_pct'] for r in results) / len(results)

    print(f"\n  Estatísticas agregadas ({len(results)} casos):")
    print(f"  EEA corretude: {eea_ok_count}/{len(results)}")
    print(f"  BM corretude:  {bm_ok_count}/{len(results)}")
    print(f"  EEA portas média:  {avg_eea:,.0f}")
    print(f"  BM portas média:   {avg_bm:,.0f}")
    print(f"  Redução média:     {avg_reduction:.1f}%")

    # Veredito da hipótese H4
    print("\n" + "=" * 70)
    print("VEREDITO HIPÓTESE H4")
    print("=" * 70)
    if avg_reduction >= 10.0 and bm_ok_count == len(results):
        print("  CONFIRMADA: Berlekamp-Massey reduz portas em >= 10%")
        print("  e mantém corretude em todos os casos testados.")
    elif bm_ok_count == len(results) and avg_reduction > 0:
        print("  PARCIAL: Berlekamp-Massey mantém corretude e reduz portas,")
        print("  mas em menos de 10% (escala pequena do teste de brinquedo).")
    else:
        print("  NÃO CONFIRMADA: Berlekamp-Massey falhou em corretude ou")
        print("  não reduziu portas neste cenário simplificado.")

    print("\nNota: Este é um teste de brinquedo (GF(17), k=4). Resultados em")
    print("escala real (Willow, distâncias 3-5) exigem simulação quântica completa.")


if __name__ == "__main__":
    run_experiment()