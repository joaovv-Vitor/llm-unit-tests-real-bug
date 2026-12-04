import argparse
import ast
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RAIZ = Path(__file__).resolve().parent
CASOS = json.loads((RAIZ / "casos.json").read_text(encoding="utf-8"))
MODELOS = {"openai": "gpt-6.2-sol", "deepseek": "deepseek-flash"}
LIMITE_DEEPSEEK = 8192
ESFORCO_CODEX = "low"



def registrar_json(caminho, dados):
    temporario = caminho.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporario.replace(caminho)


def carregar_chave(arquivo, variavel="DEEPSEEK_API_KEY"):
    chave = os.environ.get(variavel)
    if arquivo:
        for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
            correspondencia = re.fullmatch(r"\s*(?:export\s+)?" + variavel + r"\s*=\s*(.*)", linha)
            if correspondencia:
                valores = shlex.split(correspondencia[1], comments=True)
                if len(valores) == 1:
                    return valores[0]
        return None
    return chave


def gerar_deepseek(modelo, prompt, chave):
    if not chave:
        raise RuntimeError("DEEPSEEK_API_KEY ausente")
    corpo = {
        "model": modelo, "messages": [{"role": "user", "content": prompt}],
        "max_tokens": LIMITE_DEEPSEEK, "stream": True,
    }
    pedido = Request(
        "https://api.deepseek.com/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {chave}"},
    )
    eventos = []
    partes = []
    encerramento = modelo_retornado = None
    with urlopen(pedido, timeout=240) as conexao:
        for linha in conexao:
            if not linha.startswith(b"data:"):
                continue
            dados = linha[5:].strip()
            if dados == b"[DONE]":
                break
            evento = json.loads(dados)
            eventos.append(evento)
            modelo_retornado = evento.get("model") or modelo_retornado
            for escolha in evento.get("choices", []):
                partes.append(escolha.get("delta", {}).get("content") or "")
                encerramento = escolha.get("finish_reason") or encerramento
    if not eventos:
        raise RuntimeError("DeepSeek encerrou a conexão sem enviar eventos")
    return {"model": modelo_retornado, "eventos": eventos,
            "choices": [{"finish_reason": encerramento, "message": {"content": "".join(partes)}}]}


def gerar_codex(modelo, prompt):
    codex = shutil.which("codex")
    if not codex:
        raise RuntimeError("Codex CLI indisponível")
    origem = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()
    with tempfile.TemporaryDirectory(prefix="codex-piloto-") as pasta:
        raiz = Path(pasta)
        home, trabalho = raiz / "config", raiz / "sessao"
        home.mkdir()
        trabalho.mkdir()
        (home / "auth.json").symlink_to(origem / "auth.json")
        ambiente = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR") if k in os.environ}
        ambiente["CODEX_HOME"] = str(home)
        comando = [
            codex, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
            "--skip-git-repo-check", "--sandbox", "read-only", "--cd", str(trabalho),
            "--model", modelo, "-c", f'model_reasoning_effort="{ESFORCO_CODEX}"',
            "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
        ]
        for recurso in ("shell_tool", "unified_exec", "apps", "plugins", "memories", "multi_agent_v2"):
            comando.extend(("--disable", recurso))
        resultado = subprocess.run(comando + ["-"], input=prompt, text=True, capture_output=True,
                                   cwd=trabalho, env=ambiente, timeout=240)
        if resultado.returncode:
            raise RuntimeError(f"Codex terminou com código {resultado.returncode}")
        eventos = [json.loads(linha) for linha in resultado.stdout.splitlines() if linha.strip()]
        itens = [evento["item"] for evento in eventos if evento["type"] == "item.completed"]
        mensagens = [item["text"] for item in itens if item["type"] == "agent_message"]
        aceito = all(evento["item"]["type"] in {"agent_message", "reasoning"}
                     for evento in eventos if "item" in evento)
        completo = any(evento["type"] == "turn.completed" for evento in eventos)
        versao = subprocess.check_output([codex, "--version"], cwd=trabalho,
                                         env=ambiente, text=True).strip()
        return {"texto": mensagens[-1] if mensagens else "", "eventos": eventos,
                "turno_completo": completo, "sem_uso_de_ferramentas": aceito,
                "versao_codex": versao}


def extrair_texto(fornecedor, resposta):
    if fornecedor == "openai":
        if resposta["turno_completo"] and resposta["sem_uso_de_ferramentas"]:
            return resposta["texto"]
        return None
    if fornecedor == "anthropic" and "eventos" in resposta:
        # Claude Code (claude -p): mesma regra aplicada ao Codex CLI.
        if resposta["turno_completo"] and resposta["sem_uso_de_ferramentas"]:
            return resposta["texto"]
        return None
    if fornecedor == "anthropic":
        if resposta.get("stop_reason") != "end_turn":
            return None
        return "".join(b.get("text", "") for b in resposta.get("content", []) if b.get("type") == "text")
    escolha = resposta["choices"][0]
    return escolha["message"]["content"] if escolha.get("finish_reason") == "stop" else None


def extrair_suite(fornecedor, resposta, destino):
    codigo = extrair_texto(fornecedor, resposta)
    if not codigo or not codigo.strip():
        return
    codigo = codigo.strip()
    marcado = re.fullmatch(r"```(?:python|py)?\r?\n(.*)\r?\n```", codigo, re.S)
    if marcado:
        codigo = marcado[1]
    try:
        ast.parse(codigo, feature_version=9)
    except SyntaxError:
        return
    destino.write_text(codigo + "\n", encoding="utf-8")


def gerar(saida, fornecedores, casos, arquivo_chaves):
    pendentes = set()
    chave = carregar_chave(arquivo_chaves) if "deepseek" in fornecedores else None
    for fornecedor in fornecedores:
        modelo = MODELOS[fornecedor]
        for caso in casos:
            pasta = saida / caso / fornecedor
            registro = pasta / "resposta.json"
            suite = pasta / "test_gerado.py"
            if registro.exists():
                if not suite.exists():
                    extrair_suite(fornecedor, json.loads(registro.read_text(encoding="utf-8"))["resposta"], suite)
                continue
            prompt = (RAIZ / "prompts" / f"{caso}.txt").read_bytes()
            inicio = datetime.now(timezone.utc).isoformat()
            print(f"Gerando {caso}/{fornecedor}", flush=True)
            try:
                texto = prompt.decode("utf-8")
                if fornecedor == "openai":
                    resposta = gerar_codex(modelo, texto)
                else:
                    resposta = gerar_deepseek(modelo, texto, chave)
            except HTTPError as erro:
                pendentes.add(f"{caso}/{fornecedor}: HTTP {erro.code}")
                continue
            except RuntimeError as erro:
                pendentes.add(f"{caso}/{fornecedor}: {erro}")
                continue
            except (URLError, OSError, subprocess.TimeoutExpired, ValueError) as erro:
                pendentes.add(f"{caso}/{fornecedor}: {type(erro).__name__}")
                continue
            pasta.mkdir(parents=True, exist_ok=True)
            registrar_json(registro, {
                "inicio_utc": inicio,
                "prompt_sha256": hashlib.sha256(prompt).hexdigest(),
                "modelo_solicitado": modelo,
                "interface": "Codex CLI" if fornecedor == "openai" else "DeepSeek API",
                "limite_saida": None if fornecedor == "openai" else LIMITE_DEEPSEEK,
                "raciocinio_solicitado": ESFORCO_CODEX if fornecedor == "openai" else "padrão do fornecedor",
                "resposta": resposta,
            })
            extrair_suite(fornecedor, resposta, suite)
            print(f"Resposta registrada: {caso}/{fornecedor}")
    for pendencia in sorted(pendentes):
        print(pendencia, file=sys.stderr)
    return int(bool(pendentes))


def avaliar(saida, repositorio, python, tabela):
    campos = ["caso", "fornecedor", "modelo_solicitado", "modelo_retornado",
              "exit_defeituosa", "exit_corrigida", "classificacao", "evidencia"]
    logs = tabela.with_suffix(".logs")
    logs.mkdir()
    with tabela.open("x", encoding="utf-8", newline="") as destino:
        escritor = csv.DictWriter(destino, fieldnames=campos)
        escritor.writeheader()
        for caso, dados in CASOS.items():
            for fornecedor, modelo in MODELOS.items():
                pasta = saida / caso / fornecedor
                registro = pasta / "resposta.json"
                suite = pasta / "test_gerado.py"
                linha = dict(caso=caso, fornecedor=fornecedor, modelo_solicitado=modelo)
                if registro.exists():
                    resposta = json.loads(registro.read_text(encoding="utf-8"))["resposta"]
                    linha["modelo_retornado"] = resposta.get("model", "")
                if suite.exists():
                    for versao in ("defeituosa", "corrigida"):
                        log = logs / f"{caso}-{fornecedor}-{versao}.txt"
                        print(f"Avaliando {caso}/{fornecedor}/{versao}", flush=True)
                        linha[f"exit_{versao}"] = executar(repositorio, python, dados[versao], suite,
                                                          log)
                    linha["classificacao"] = "revisar"
                elif registro.exists():
                    linha["classificacao"] = "saida_sem_suite"
                else:
                    linha["classificacao"] = "geracao_pendente"
                escritor.writerow(linha)
                destino.flush()


def executar(repositorio, python, commit, suite, log):
    arquivo = subprocess.check_output(["git", "-C", repositorio, "archive", commit])
    with tempfile.TemporaryDirectory() as pasta:
        raiz = Path(pasta)
        with tarfile.open(fileobj=io.BytesIO(arquivo), mode="r:") as pacote:
            pacote.extractall(raiz, filter="data")
        (raiz / "test_gerado.py").write_bytes(suite.read_bytes())
        ambiente = {"PATH": os.defpath, "HOME": pasta, "TMPDIR": pasta, "PYTHONPATH": pasta,
                    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        comando = [python, "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "test_gerado.py"]
        with log.open("w", encoding="utf-8") as destino:
            destino.write(f"Commit: {commit}\nSuíte SHA-256: {hashlib.sha256(suite.read_bytes()).hexdigest()}\n")
            destino.flush()
            try:
                resultado = subprocess.run(comando, cwd=raiz, env=ambiente, stdout=destino,
                                           stderr=subprocess.STDOUT, timeout=60)
            except subprocess.TimeoutExpired:
                destino.write("\nLimite de 60 segundos atingido.\n")
                return "timeout"
            destino.write(f"\nCódigo de saída: {resultado.returncode}\n")
            return resultado.returncode


def main():
    parser = argparse.ArgumentParser(description="Piloto de geração de testes para duas regressões do tqdm.")
    modos = parser.add_subparsers(dest="modo", required=True)
    coleta = modos.add_parser("gerar")
    coleta.add_argument("saida", type=Path)
    coleta.add_argument("--fornecedor", choices=MODELOS)
    coleta.add_argument("--caso", choices=CASOS)
    coleta.add_argument("--deepseek-env", type=Path)
    execucao = modos.add_parser("avaliar")
    execucao.add_argument("saida", type=Path)
    execucao.add_argument("repositorio", type=Path)
    execucao.add_argument("python", type=Path)
    execucao.add_argument("tabela", type=Path)
    args = parser.parse_args()
    if args.modo == "gerar":
        fornecedores = [args.fornecedor] if args.fornecedor else MODELOS
        casos = [args.caso] if args.caso else CASOS
        return gerar(args.saida, fornecedores, casos, args.deepseek_env)
    python = args.python.absolute()
    avaliar(args.saida, args.repositorio.absolute(), python, args.tabela)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
