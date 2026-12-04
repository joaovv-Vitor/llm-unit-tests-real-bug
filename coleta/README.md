# Coleta principal de testes gerados por LLM

A coleta de 28 de novembro de 2026, no horário de Fortaleza (UTC−3), avaliou seis casos do BugsInPy no projeto `tqdm`. Em 3 de dezembro de 2026, os mesmos prompts foram enviados ao Claude Sonnet 5.5. Cada modelo recebeu duas vezes o prompt de cada caso em sessões independentes. O desfecho principal por modelo é a proporção de casos com ao menos uma detecção nas duas tentativas.

| Modelo | Suítes válidas | Detecções por tentativa | Defeitos detectados |
| --- | ---: | ---: | ---: |
| GPT-6.2 Sol | 5/12 (41,7%) | 2/12 (16,7%) | 2/6 (33,3%) |
| DeepSeek Flash | 1/12 (8,3%) | 0/12 | 0/6 |
| Claude Sonnet 5.5 | 6/12 (50,0%) | 0/12 | 0/6 |

As 36 respostas deram origem a suítes e foram executadas nos dois commits de cada caso, totalizando 72 execuções. O GPT teve sete suítes com falha na versão corrigida. No DeepSeek, nove suítes tinham falhas na corrigida e duas pararam na coleta do pytest por importação incompatível com a versão histórica de `tqdm`. No Claude, seis suítes tinham falhas na corrigida, e as seis válidas passaram também na defeituosa.

- **Caso 02, GPT, tentativa 2.** O teste esperava uma string de progresso na chamada a `format_meter` sem largura informada. A versão defeituosa devolveu `None`. Na corrigida, os 39 testes passaram. [Log da versão defeituosa](avaliacao/logs/02-openai-2-defeituosa.txt)
- **Caso 08, GPT, tentativa 1.** O teste esperava que `format_meter` respeitasse os segmentos de texto de um formato personalizado. A versão defeituosa usou os segmentos padrão. Na corrigida, os 15 testes passaram. [Log da versão defeituosa](avaliacao/logs/08-openai-1-defeituosa.txt)

A tabela contém os estados por tentativa e a evidência das detecções. Os logs registram o commit avaliado, o hash da suíte e a saída do pytest. O teste de referência de cada caso foi extraído do commit corrigido e aplicado sem alterações nos dois commits. O Codex conferiu as falhas em relação aos controles e aos trechos corrigidos. [Resultados por tentativa](resultados.csv) · [Logs](avaliacao/logs)

## Protocolo

- **Corpus.** Triagem em ordem de identificador dos casos restantes de `tqdm` no BugsInPy, cujo checkout estava no commit `11c5f1eea954a42132cfd06bf257766a7963e0fd`. Os casos 01 e 04 foram usados no piloto. Os casos 02, 03, 05, 07, 08 e 09 passaram no controle da versão corrigida e apresentaram falhas pertinentes na defeituosa. O caso 06 excedeu 40 segundos na versão corrigida. O caso 09 reúne dois comportamentos sob um mesmo identificador do benchmark. [Triagem](candidatos.json) · [Controles humanos](controles)
- **Entrada.** Mesmo prompt por caso para todos os modelos e tentativas. Ele contém a interface, trechos do commit defeituoso e a lista de dependências disponíveis. Os hashes dos prompts fixados e os commits estão no manifesto. As duas versões das licenças históricas acompanham os trechos de código. [Manifesto](casos.json) · [Prompts](prompts)
- **Geração.** GPT-6.2 Sol solicitado como `gpt-6.2-sol` no Codex CLI 0.172.0 com esforço `low`, em sessão efêmera e diretório vazio por tentativa, com ferramentas de terminal e busca desativadas. Os eventos confirmaram 12 sessões distintas, sem chamadas a ferramentas. DeepSeek Flash solicitado como `deepseek-flash` pela API oficial, com raciocínio desativado e limite de 8.192 tokens de saída. Claude Sonnet 5.5 solicitado como `claude-sonnet-5-5` no Claude Code 2.1.336 (`claude -p`), autenticado por assinatura, com esforço `low`, sem ferramentas (`--tools ""`), sem MCP, sem persistência de sessão e diretório vazio por tentativa ([`gerar_claude.ps1`](gerar_claude.ps1)). O raciocínio adaptativo não pode ser desativado nessa interface. Os eventos confirmaram 12 sessões de um turno, sem ferramentas, e [`importar_claude_code.py`](importar_claude_code.py) converteu os eventos em `resposta.json` com o mesmo extrator. As interfaces de geração e seus limites integram as condições comparadas. [Respostas brutas e suítes](execucoes)
- **Extração.** Código Python válido para 3.9 ou um único bloco de código Python, com prosa externa permitida. O extrator preserva as respostas brutas e a lógica da suíte.
- **Execução.** Python 3.9.6, pytest 7.4.4, macOS 27.0.1 ARM64 e dependências fixadas no piloto. NumPy estava ausente. A mesma suíte foi executada em árvores temporárias dos dois commits, com limite de 60 segundos, rede bloqueada e acesso de leitura à pasta de usuário bloqueado no sandbox do macOS. As suítes do Claude foram avaliadas em Linux x86_64 com as mesmas versões, rede bloqueada por `unshare -n` (`EXECUTOR_LINUX=1`). Nesse ambiente, as 24 suítes anteriores repetiram os 48 resultados registrados em macOS.
- **Classificação.** Uma suíte é válida se tiver código de saída zero e ao menos um teste aprovado na versão corrigida. Uma detecção exige também uma falha na versão defeituosa atribuível à regressão. O defeito é contado uma vez por modelo, mesmo quando as duas tentativas o revelam.

A interpretação se limita a seis casos de um projeto e às configurações registradas. Há casos do mesmo projeto que exercitam funções relacionadas.

## Análise complementar

O script [`analise_complementar.py`](analise_complementar.py) lê [`execucoes.json`](avaliacao/execucoes.json) e [`resultados.csv`](resultados.csv). Pode ser executado de qualquer diretório, com Python 3.9 ou posterior, sem credenciais e sem reexecutar os testes.

- **Detecção por defeito.** O numerador conta os casos com pelo menos uma tentativa classificada como detecção no CSV. O denominador conta os seis casos avaliados por modelo. O intervalo de Wilson de 95% descreve a incerteza sob um modelo binomial. Com casos de um único projeto, seu uso aqui é descritivo.
- **Aprovação por teste na versão corrigida.** O denominador é a soma de testes aprovados e com falha. Erros de coleta ficam fora dessa proporção, que conta cada teste executado e dá maior peso a suítes maiores. As tentativas com erro de coleta continuam no denominador da validade por suíte.
- **Testes candidatos em suítes inválidas.** Entre as tentativas em que o pytest retornou falhas nas duas versões, os testes aprovados na corrigida e com falha na defeituosa são pareados pelo nome registrado no JUnit. Nomes repetidos na mesma execução, de classes distintas, ficam fora do pareamento. São candidatos para inspeção. A classificação de detecção do estudo considera a validade da suíte completa e a atribuição da falha ao defeito.

## Reexecução

Use os checkouts locais do BugsInPy e do `tqdm` com os commits registrados, Python 3.12 ou posterior para os scripts, Python 3.9 para o pytest e o arquivo [de dependências do piloto](../piloto/requirements.txt).

A partir deste diretório, configure estas variáveis para apontar para os caminhos locais.

```sh
export BUGSINPY_CHECKOUT=/caminho/BugsInPy
export TQDM_CHECKOUT=/caminho/tqdm
export PYTEST_PYTHON=/caminho/venv/bin/python
export DEEPSEEK_ENV=/caminho/privado/.env
```

Para repetir os controles e a coleta em diretórios novos, use os seguintes comandos.

```sh
mkdir -p controles-repeticao/controles
python3 validar_referencias.py "$BUGSINPY_CHECKOUT" "$TQDM_CHECKOUT" \
    "$PYTEST_PYTHON" "$PWD/rodar_pytest.py" controles-repeticao
python3 coletar.py execucoes-repeticao openai
python3 coletar.py execucoes-repeticao deepseek --deepseek-env "$DEEPSEEK_ENV"
```

Para o Claude, execute `gerar_claude.ps1` no PowerShell com o Claude Code instalado e autenticado, copie a pasta `execucoes` gerada e converta os eventos.

```sh
python3 importar_claude_code.py execucoes-repeticao versao_claude_code.txt
```

Após revisar as suítes geradas, execute `avaliar.py` em macOS com `sandbox-exec` disponível ou em Linux com `EXECUTOR_LINUX=1`.

```sh
python3 avaliar.py execucoes-repeticao "$TQDM_CHECKOUT" "$PYTEST_PYTHON" avaliacao-repeticao
```

O arquivo `execucoes.json` da avaliação reúne os resultados do pytest. A atribuição ao defeito é feita a partir dos logs e da comparação com os controles.
