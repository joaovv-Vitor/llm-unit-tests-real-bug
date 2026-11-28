import concurrent.futures
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def git_obj(repo, obj):
    return subprocess.check_output(["git", "-C", repo, "show", obj])


def validar(benchmark, repositorio, python, executor, raiz, id_):
    dados = benchmark / "projects" / "tqdm" / "bugs" / str(int(id_))
    info = dict(re.findall(r'^(\w+)="([^"]+)"', (dados / "bug.info").read_text(), re.M))
    testes = re.findall(r'\b(tqdm/[^\s]+::[\w]+)', (dados / "run_test.sh").read_text())
    assert testes and all(teste.split("::")[0] == info["test_file"] for teste in testes)
    defeituosa, corrigida = info["buggy_commit_id"], info["fixed_commit_id"]
    conteudo = git_obj(repositorio, f"{corrigida}:{info['test_file']}")
    resultados = {}
    for versao, commit in dict(defeituosa=defeituosa, corrigida=corrigida).items():
        arquivo = subprocess.check_output(["git", "-C", repositorio, "archive", commit])
        log = raiz / "controles" / f"{id_}-{versao}.txt"
        with tempfile.TemporaryDirectory() as pasta:
            checkout = Path(pasta)
            with tarfile.open(fileobj=io.BytesIO(arquivo), mode="r:") as pacote:
                pacote.extractall(checkout, filter="data")
            (checkout / info["test_file"]).write_bytes(conteudo)
            ambiente = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1",
                        "PYTHONPATH": pasta}
            comando = [python, "-B", executor, "-q", "--tb=short", "-p", "no:cacheprovider", *testes]
            with log.open("w", encoding="utf-8") as saida:
                saida.write(f"Commit do código: {commit}\nCommit do teste: {corrigida}\nTestes: {testes}\n")
                saida.flush()
                try:
                    resultados[versao] = subprocess.run(comando, cwd=checkout, env=ambiente, stdout=saida,
                                                       stderr=subprocess.STDOUT, timeout=40).returncode
                except subprocess.TimeoutExpired:
                    resultados[versao] = "timeout"
                saida.write(f"\nCódigo de saída: {resultados[versao]}\n")
    print(id_, resultados, flush=True)
    return id_, dict(defeituosa=defeituosa, corrigida=corrigida, referencias=testes, controles=resultados)


def main():
    benchmark, repo, python, executor, pasta = sys.argv[1:]
    raiz = Path(pasta)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        tarefas = [pool.submit(validar, Path(benchmark), repo, python, executor, raiz, id_)
                   for id_ in ("02", "03", "05", "06", "07", "08", "09")]
        casos = dict(t.result() for t in tarefas)
    (raiz / "candidatos.json").write_text(json.dumps(casos, indent=2) + "\n")


if __name__ == "__main__":
    main()
