"""Importa as respostas do Claude Code (claude -p) geradas por gerar_claude.ps1.

Lê execucoes/<caso>/anthropic/<tentativa>/eventos.jsonl e meta.json, grava
resposta.json no formato da coleta e extrai test_gerado.py com o mesmo
extrator usado para os demais modelos.

Uso: python3 importar_claude_code.py execucoes versao_claude_code.txt
"""
import argparse
import json
from pathlib import Path

import coletar
import piloto

ARGUMENTOS = ("-p --model claude-sonnet-5-5 --effort low --tools \"\" --strict-mcp-config "
              "--setting-sources project --disable-slash-commands --no-session-persistence "
              "--output-format stream-json --verbose")


def importar(pasta, versao):
    caso, tentativa = pasta.parent.parent.name, int(pasta.name)
    meta = json.loads((pasta / "meta.json").read_text(encoding="utf-8-sig"))
    if meta["prompt_sha256"] != coletar.CASOS[caso]["prompt_sha256"]:
        raise ValueError(f"Prompt divergente: {caso}")
    eventos = [json.loads(linha) for linha in
               (pasta / "eventos.jsonl").read_text(encoding="utf-8-sig").splitlines() if linha.strip()]
    inicio = next(e for e in eventos if e.get("type") == "system" and e.get("subtype") == "init")
    final = [e for e in eventos if e.get("type") == "result"][-1]
    blocos = [b for e in eventos if e.get("type") == "assistant" for b in e["message"]["content"]]
    resposta = {
        "texto": final.get("result", ""),
        "eventos": eventos,
        "turno_completo": final.get("subtype") == "success" and not final.get("is_error")
                          and final.get("stop_reason") == "end_turn",
        "sem_uso_de_ferramentas": inicio.get("tools") == [] and
                                  all(b["type"] in ("text", "thinking") for b in blocos),
        "autenticacao_por_assinatura": inicio.get("apiKeySource") == "none",
        "versao_claude_code": versao,
        "argumentos": ARGUMENTOS,
    }
    coleta = {
        "inicio_utc": meta["inicio_utc"], "caso": caso, "tentativa": tentativa,
        "prompt_sha256": meta["prompt_sha256"], "modelo_solicitado": inicio.get("model"),
        "modo_raciocinio": "effort low (raciocínio adaptativo)", "limite_saida": None,
        "interface": "Claude Code CLI", "resposta": resposta,
    }
    coleta["extracao"] = coletar.extrair("anthropic", resposta, pasta / "test_gerado.py")
    piloto.registrar_json(pasta / "resposta.json", coleta)
    print(f"{caso}/{tentativa}: {coleta['extracao']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("execucoes", type=Path)
    parser.add_argument("versao", type=Path)
    args = parser.parse_args()
    versao = args.versao.read_text(encoding="utf-8-sig").strip()
    for pasta in sorted(args.execucoes.glob("*/anthropic/*")):
        importar(pasta, versao)


if __name__ == "__main__":
    main()
