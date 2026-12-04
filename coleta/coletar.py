import argparse
import ast
import concurrent.futures
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ.parent / "piloto"))
import piloto

CASOS = json.loads((RAIZ / "casos.json").read_text())
LIMITE = 8192
TENTATIVAS = (1, 2)
MODELOS = {**piloto.MODELOS, "anthropic": "claude-sonnet-5-5"}
# Menor configuração de raciocínio aceita pelo Claude Sonnet 5.5: sem raciocínio prévio.
RACIOCINIO_ANTHROPIC = "between_tools"


def gerar_deepseek(prompt, chave):
    dados = {
        "model": piloto.MODELOS["deepseek"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": LIMITE,
        "thinking": {"type": "disabled"},
    }
    pedido = Request("https://api.deepseek.com/chat/completions",
                     data=json.dumps(dados).encode(),
                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {chave}"})
    with urlopen(pedido, timeout=120) as resposta:
        return json.load(resposta)


def gerar_anthropic(prompt, chave):
    dados = {
        "model": MODELOS["anthropic"],
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": LIMITE,
        "thinking": {"type": RACIOCINIO_ANTHROPIC},
    }
    pedido = Request("https://api.anthropic.com/v1/messages",
                     data=json.dumps(dados).encode(),
                     headers={"content-type": "application/json", "x-api-key": chave,
                              "anthropic-version": "2023-06-01"})
    with urlopen(pedido, timeout=240) as resposta:
        return json.load(resposta)


def extrair(fornecedor, resposta, destino):
    texto = piloto.extrair_texto(fornecedor, resposta)
    if not texto or not texto.strip():
        return "saida_incompleta_ou_vazia"
    texto = texto.strip()
    try:
        ast.parse(texto, feature_version=9)
    except SyntaxError:
        blocos = re.findall(r"^```(?:python|py)?[ \t]*\r?\n([\s\S]*?)^```[ \t]*$", texto, re.M | re.I)
        cercas = re.findall(r"^```[^\r\n]*$", texto, re.M)
        if len(blocos) != 1 or len(cercas) != 2:
            return "formato_invalido"
        texto = blocos[0].rstrip()
        try:
            ast.parse(texto, feature_version=9)
        except SyntaxError:
            return "sintaxe_invalida"
    destino.write_text(texto + "\n", encoding="utf-8")
    return "extraida"


def gerar(saida, fornecedor, caso, tentativa, chave):
    pasta = saida / caso / fornecedor / str(tentativa)
    pasta.mkdir(parents=True, exist_ok=True)
    registro = pasta / "resposta.json"
    if registro.is_file():
        return
    prompt = (RAIZ / "prompts" / f"{caso}.txt").read_bytes()
    sha = hashlib.sha256(prompt).hexdigest()
    if sha != CASOS[caso]["prompt_sha256"]:
        raise ValueError(f"Prompt alterado após fixação: {caso}")
    inicio = datetime.now(timezone.utc).isoformat()
    print(f"Início {caso}/{fornecedor}/{tentativa}", flush=True)
    modo = {"openai": "low", "deepseek": "disabled", "anthropic": RACIOCINIO_ANTHROPIC}[fornecedor]
    modelo = MODELOS[fornecedor]
    try:
        if fornecedor == "openai":
            resposta = piloto.gerar_codex(modelo, prompt.decode("utf-8"))
        elif fornecedor == "anthropic":
            resposta = gerar_anthropic(prompt.decode("utf-8"), chave)
        else:
            resposta = gerar_deepseek(prompt.decode("utf-8"), chave)
    except (HTTPError, URLError, OSError, subprocess.TimeoutExpired, RuntimeError, ValueError) as erro:
        falha = f"HTTP {erro.code}" if isinstance(erro, HTTPError) else str(erro) if isinstance(erro, RuntimeError) else type(erro).__name__
        with (pasta / "infraestrutura.jsonl").open("a", encoding="utf-8") as arq:
            arq.write(json.dumps({"inicio_utc": inicio, "falha": falha}, ensure_ascii=False) + "\n")
        print(f"Infraestrutura {caso}/{fornecedor}/{tentativa}: {falha}", flush=True)
        return
    coleta = {
        "inicio_utc": inicio, "caso": caso, "tentativa": tentativa, "prompt_sha256": sha,
        "modelo_solicitado": modelo, "modo_raciocinio": modo,
        "limite_saida": None if fornecedor == "openai" else LIMITE,
        "resposta": resposta,
    }
    coleta["extracao"] = extrair(fornecedor, resposta, pasta / "test_gerado.py")
    piloto.registrar_json(registro, coleta)
    print(f"Fim {caso}/{fornecedor}/{tentativa} {coleta['extracao']}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("saida", type=Path)
    parser.add_argument("fornecedor", choices=MODELOS)
    parser.add_argument("--deepseek-env", type=Path)
    parser.add_argument("--anthropic-env", type=Path)
    parser.add_argument("--paralelismo", type=int, default=3)
    args = parser.parse_args()
    chave = None
    if args.fornecedor == "deepseek":
        chave = piloto.carregar_chave(args.deepseek_env)
        if not chave:
            parser.error("DEEPSEEK_API_KEY ausente")
    if args.fornecedor == "anthropic":
        chave = piloto.carregar_chave(args.anthropic_env, "ANTHROPIC_API_KEY")
        if not chave:
            parser.error("ANTHROPIC_API_KEY ausente")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.paralelismo) as pool:
        tarefas = [pool.submit(gerar, args.saida, args.fornecedor, caso, tentativa, chave)
                   for caso in CASOS for tentativa in TENTATIVAS]
        for tarefa in tarefas:
            tarefa.result()


if __name__ == "__main__":
    main()
