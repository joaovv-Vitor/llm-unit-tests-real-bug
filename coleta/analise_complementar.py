"""Reproduz a análise complementar a partir dos registros da coleta principal."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist


RAIZ = Path(__file__).resolve().parent
MODELOS = {"openai": "GPT-6.2 Sol", "deepseek": "DeepSeek Flash", "anthropic": "Claude Sonnet 5.5"}


def intervalo_wilson(sucessos, total):
    z = NormalDist().inv_cdf(0.975)
    proporcao = sucessos / total
    denominador = 1 + z**2 / total
    centro = (proporcao + z**2 / (2 * total)) / denominador
    margem = z * sqrt(proporcao * (1 - proporcao) / total + z**2 / (4 * total**2))
    margem /= denominador
    return max(0.0, centro - margem), min(1.0, centro + margem)


def porcentagem(proporcao):
    return f"{proporcao:.1%}".replace(".", ",")


def analisar(execucoes, classificacoes):
    casos = defaultdict(set)
    detectados = defaultdict(set)
    desfechos = defaultdict(Counter)
    testes = defaultdict(Counter)
    erros_coleta = defaultdict(list)
    candidatos = []
    chaves_vistas = set()

    for registro in execucoes:
        caso, fornecedor, tentativa = (
            registro["caso"], registro["fornecedor"], int(registro["tentativa"])
        )
        chave = (caso, fornecedor, tentativa)
        if chave in chaves_vistas or chave not in classificacoes:
            raise ValueError(f"Tentativa duplicada ou sem classificação: {chave}")
        chaves_vistas.add(chave)
        casos[fornecedor].add(caso)
        desfechos[fornecedor]["tentativas"] += 1

        corrigida = registro.get("corrigida", {})
        defeituosa = registro.get("defeituosa", {})
        resultados_corrigida = corrigida.get("testes", [])
        contagens = Counter(teste["resultado"] for teste in resultados_corrigida)
        valida = corrigida.get("codigo") == 0 and contagens["passed"] > 0
        classificacao = classificacoes[chave]
        if valida != (classificacao["suite_valida"] == "1"):
            raise ValueError(f"Validade diverge do CSV: {chave}")
        if valida:
            desfechos[fornecedor]["validas"] += 1
        if classificacao["deteccao"] == "1":
            if not valida:
                raise ValueError(f"Detecção registrada para suíte inválida: {chave}")
            detectados[fornecedor].add(caso)

        if corrigida.get("codigo") == 2:
            erros_coleta[fornecedor].append((caso, tentativa))
            continue
        testes[fornecedor].update(contagens)

        if corrigida.get("codigo") != 1 or defeituosa.get("codigo") != 1:
            continue
        # O JUnit registra só o nome do teste; nomes repetidos em classes distintas
        # ficam fora do pareamento por serem ambíguos.
        repetidos = {
            nome for testes_versao in (resultados_corrigida, defeituosa["testes"])
            for nome, vezes in Counter(teste["nome"] for teste in testes_versao).items() if vezes > 1
        }
        aprovados_corrigida = {
            teste["nome"] for teste in resultados_corrigida
            if teste["resultado"] == "passed" and teste["nome"] not in repetidos
        }
        falharam_defeituosa = {
            teste["nome"] for teste in defeituosa["testes"]
            if teste["resultado"] == "failure" and teste["nome"] not in repetidos
        }
        quantidade = len(aprovados_corrigida & falharam_defeituosa)
        if quantidade:
            candidatos.append((quantidade, caso, fornecedor, tentativa))

    if chaves_vistas != classificacoes.keys():
        raise ValueError("Há tentativas no CSV que faltam no JSON.")

    print("Detecção por defeito e validade por tentativa")
    for fornecedor in MODELOS:
        if fornecedor not in casos:
            continue
        quantidade, total = len(detectados[fornecedor]), len(casos[fornecedor])
        inferior, superior = intervalo_wilson(quantidade, total)
        validas, tentativas = desfechos[fornecedor]["validas"], desfechos[fornecedor]["tentativas"]
        print(f"{MODELOS[fornecedor]}: {quantidade}/{total} defeitos detectados "
              f"({porcentagem(quantidade / total)}; IC 95% de Wilson "
              f"{porcentagem(inferior)}–{porcentagem(superior)}); "
              f"{validas}/{tentativas} suítes válidas")

    print("\nAprovação de testes individuais na versão corrigida")
    for fornecedor in MODELOS:
        if fornecedor not in casos:
            continue
        contagens = testes[fornecedor]
        aprovados, falhas = contagens["passed"], contagens["failure"]
        total = aprovados + falhas
        taxa = porcentagem(aprovados / total) if total else "sem testes com resultado"
        print(f"{MODELOS[fornecedor]}: {aprovados}/{total} ({taxa}); {falhas} falhas")
        for caso, tentativa in sorted(erros_coleta[fornecedor]):
            print(f"  Erro de coleta excluído do denominador: caso {caso}, tentativa {tentativa}")

    print("\nTestes candidatos em suítes inválidas (sem atribuição ao defeito)")
    for quantidade, caso, fornecedor, tentativa in sorted(candidatos, key=lambda item: item[1:]):
        print(f"Caso {caso}, {MODELOS[fornecedor]}, tentativa {tentativa}: {quantidade}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execucoes", type=Path, default=RAIZ / "avaliacao" / "execucoes.json")
    parser.add_argument("--classificacoes", type=Path, default=RAIZ / "resultados.csv")
    args = parser.parse_args()

    try:
        execucoes = json.loads(args.execucoes.read_text(encoding="utf-8"))
        with args.classificacoes.open(encoding="utf-8", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo))
        classificacoes = {
            (linha["caso"], linha["modelo"], int(linha["tentativa"])): linha for linha in linhas
        }
        if len(classificacoes) != len(linhas):
            raise ValueError("Há tentativas duplicadas no CSV.")
        analisar(execucoes, classificacoes)
    except (OSError, ValueError, KeyError) as erro:
        parser.exit(1, f"Erro na análise: {erro}\n")


if __name__ == "__main__":
    main()
