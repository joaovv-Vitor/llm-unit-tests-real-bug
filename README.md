# llm-unit-tests-real-bug

Artefato de um estudo exploratório sobre a detecção de defeitos funcionais reais em Python por testes unitários gerados por LLMs.

- [Piloto no tqdm](piloto/README.md)
- [Coleta principal, protocolo e instruções de reprodução](coleta/README.md)
- [Resultados por tentativa](coleta/resultados.csv)

## Reproduzir a análise complementar

Na raiz do repositório, execute com Python 3.9 ou posterior.

```sh
python3 coleta/analise_complementar.py
```

O script usa apenas a biblioteca padrão. A entrada consiste nos [resultados por teste](coleta/avaliacao/execucoes.json) e nas [classificações por tentativa](coleta/resultados.csv). Ele calcula os intervalos de Wilson de 95% por modelo, a proporção de testes aprovados na versão corrigida e as contagens de testes candidatos em suítes inválidas. O [protocolo](coleta/README.md#análise-complementar) descreve os denominadores.

## Licenças

A [licença MIT](LICENSE) se aplica aos scripts originais da equipe. Os trechos de código do `tqdm` nos prompts mantêm as licenças correspondentes às versões históricas, incluídas no [piloto](piloto/LICENCA-tqdm.txt) e na coleta principal ([MIT](coleta/LICENSE-tqdm.txt) e [MPL-2.0/MIT](coleta/LICENCE-tqdm.txt)).
