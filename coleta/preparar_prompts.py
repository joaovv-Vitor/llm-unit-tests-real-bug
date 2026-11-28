import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path


RAIZ = Path(__file__).resolve().parent
INSTRUCAO = """Escreva uma suíte de testes unitários em Python usando pytest para a interface apresentada abaixo. Verifique o comportamento esperado com asserções. O ambiente contém Python 3.9, pytest e tqdm. Use somente essas dependências e a biblioteca padrão. Retorne um arquivo Python de testes, em texto puro ou em um único bloco de código Python."""
MAPA = {
    "02": ("from tqdm import tqdm\n# Use tqdm.format_meter(...).",
           [("tqdm/std.py", ["tqdm.format_meter"]), ("tqdm/utils.py", ["disp_trim"])]),
    "03": ("from tqdm import tqdm\n# Use tqdm(...) e as operações nativas de Python sobre a instância.",
           [("tqdm/_tqdm.py", ["tqdm.__init__", "tqdm.__len__"])]),
    "05": ("from tqdm import tqdm\n# Use tqdm(...) e as operações nativas de Python sobre a instância.",
           [("tqdm/_tqdm.py", ["tqdm.__init__", "tqdm.__len__"])]),
    "07": ("from tqdm import main\n# Use main() como ponto de entrada da CLI.",
           [("tqdm/_main.py", ["RE_OPTS", "RE_SHLEX", "UNSUPPORTED_OPTS", "cast", "posix_pipe", "main"])]),
    "08": ("from tqdm import tqdm\n# Use tqdm.format_meter(...).",
           [("tqdm/_tqdm.py", ["tqdm.format_meter"])]),
    "09": ("from tqdm import tqdm\n# Use a interface pública da classe tqdm.",
           [("tqdm/_tqdm.py", ["format_sizeof", "format_meter", "tqdm.__init__", "tqdm.__len__", "tqdm.update"])]),
}


def recortar(fonte, nomes):
    arvore = ast.parse(fonte)
    linhas = fonte.splitlines(keepends=True)
    recortes = []
    classe_anterior = None
    for nome in nomes:
        classe, ponto, membro = nome.partition(".")
        if ponto:
            no_classe, = [n for n in arvore.body if isinstance(n, ast.ClassDef) and n.name == classe]
            no, = [n for n in no_classe.body if getattr(n, "name", None) == membro]
            if classe != classe_anterior:
                recortes.append(linhas[no_classe.lineno - 1])
            classe_anterior = classe
        else:
            classe_anterior = None
            no, = [n for n in arvore.body if getattr(n, "name", None) == nome
                   or (isinstance(n, ast.Assign) and any(getattr(t, "id", None) == nome for t in n.targets))]
        inicio = min([no.lineno] + [d.lineno for d in getattr(no, "decorator_list", [])])
        recortes.append("".join(linhas[inicio - 1:no.end_lineno]) + "\n")
    return "".join(recortes).rstrip() + "\n"


def main():
    repo = sys.argv[1]
    candidatos = json.loads((RAIZ / "candidatos.json").read_text())
    casos = {}
    licencas = {}
    for id_, (interface, trechos) in MAPA.items():
        dados = candidatos[id_]
        assert dados["controles"] == {"defeituosa": 1, "corrigida": 0}
        versao = dados["defeituosa"]
        nome_licenca = "LICENSE" if id_ == "09" else "LICENCE"
        licencas[nome_licenca] = subprocess.check_output(["git", "-C", repo, "show", f"{versao}:{nome_licenca}"])
        fontes = []
        for arquivo, nomes in trechos:
            fonte = subprocess.check_output(["git", "-C", repo, "show", f"{versao}:{arquivo}"], text=True)
            fontes.append(f"# Arquivo {arquivo}\n" + recortar(fonte, nomes))
        prompt = f"{INSTRUCAO}\n\nInterface\n{interface}\n\nTrechos da implementação\n" + "\n".join(fontes)
        arquivo = RAIZ / "prompts" / f"{id_}.txt"
        arquivo.write_text(prompt, encoding="utf-8")
        casos[id_] = dict(dados, fontes=trechos, prompt_sha256=hashlib.sha256(arquivo.read_bytes()).hexdigest())
    for nome, conteudo in licencas.items():
        (RAIZ / f"{nome}-tqdm.txt").write_bytes(conteudo)
    (RAIZ / "casos.json").write_text(json.dumps(casos, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
