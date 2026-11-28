# Piloto de geração de testes

Os casos 01 e 04 correspondem aos defeitos `tqdm-1` e `tqdm-4` do BugsInPy. O arquivo `casos.json` registra a origem do código e os commits usados para a avaliação. Os prompts de cada caso foram extraídos da versão defeituosa e incluem a assinatura, a implementação e a interface pública. Os dois usam a mesma instrução. A licença dos trechos do tqdm está em [LICENCA-tqdm.txt](LICENCA-tqdm.txt).

Cada modelo recebe o mesmo prompt para um dado caso. O GPT-6.2 Sol usa uma sessão efêmera do Codex CLI por caso, com diretório vazio, configuração de usuário ignorada, esforço de raciocínio `low` e ferramentas de terminal e busca desativadas. O DeepSeek usa a API oficial em chamadas independentes, com limite de saída solicitado de 8.192 tokens e raciocínio padrão do fornecedor. O Codex CLI usa seu orçamento de saída. Os registros incluem a versão do cliente e o modelo solicitado ou retornado, conforme a interface.

| Caso | Modelo solicitado | Geração | Versão defeituosa | Versão corrigida |
| --- | --- | --- | --- | --- |
| 01 | `gpt-6.2-sol` | Suíte extraída | 5 passaram, 3 ignorados | 4 passaram, 1 falhou, 3 ignorados |
| 01 | `deepseek-flash` | Limite de saída, sem código | Sem suíte | Sem suíte |
| 04 | `gpt-6.2-sol` | Suíte extraída | 17 passaram | 17 passaram |
| 04 | `deepseek-flash` | Limite de saída, sem código | Sem suíte | Sem suíte |

No piloto de 28 de novembro de 2026, as quatro respostas registradas produziram duas suítes executáveis e uma suíte válida na versão corrigida. Nenhuma revelou a regressão segundo o critério do estudo. A avaliação usou Python 3.9.6 e pytest 7.4.4. [Classificações e evidências](resultados.csv) · [Logs do pytest](resultados.logs)

No caso 01, o GPT gerou um teste que exige que o argumento `start` seja repassado ao construtor, como na implementação defeituosa. Essa asserção passa na versão defeituosa e falha na corrigida. Três parametrizações dependem do NumPy e foram ignoradas pelo pytest no ambiente do piloto.

No caso 04, os testes do GPT usam total desconhecido e escala numérica maior que um em chamadas distintas. A combinação que produz a falha ficou sem cobertura.

Nos dois casos, o DeepSeek retornou `finish_reason=length` e informou 8.192 tokens de raciocínio, com conteúdo final vazio. No caso 01, a chamada inicial teve timeout sem resposta recuperada. A repetição em streaming manteve o mesmo modelo, prompt e limite. A resposta do caso 04 foi obtida sem streaming.

## Execução

Use Python 3.12 ou posterior para o orquestrador, Codex CLI autenticado e `DEEPSEEK_API_KEY` no ambiente ou em arquivo local indicado por `--deepseek-env`. Execute os comandos a partir deste diretório.

```sh
python3 piloto.py gerar execucoes
```

O script salva os eventos do Codex ou da API do DeepSeek e a suíte extraída. A extração aceita uma resposta Python ou um único bloco de código Markdown e preserva a lógica dos testes. Saídas incompletas e respostas sem código Python válido ficam registradas com a resposta original. Uma resposta já registrada é reutilizada em execuções posteriores.

Para a avaliação, use um clone do tqdm com histórico completo e Python 3.9, conforme o ambiente dos controles humanos. Revise o código recebido antes de executar as suítes.

```sh
python3.9 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
python3 piloto.py avaliar execucoes /caminho/para/tqdm .venv/bin/python resultados.csv
```

O avaliador usa uma cópia temporária do commit em cada execução e a mesma suíte para as duas versões. Os logs registram os commits, o hash da suíte e a saída do pytest. A tabela apresenta uma linha para cada combinação de caso e modelo.

Conte uma detecção quando houver testes executados com sucesso na versão corrigida, a suíte inteira passar nela e uma falha na versão defeituosa corresponder ao comportamento investigado. Confirme a causa nos logs e anote a evidência em `resultados.csv`. Falhas de infraestrutura e gerações pendentes ficam fora da avaliação de detecção até que haja uma execução válida.
