import argparse
import concurrent.futures
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from xml.etree import ElementTree

RAIZ = Path(__file__).resolve().parent
CASOS = json.loads((RAIZ / "casos.json").read_text())


def executar(repositorio, python, commit, suite, log):
    arquivo = subprocess.check_output(["git", "-C", repositorio, "archive", commit])
    with tempfile.TemporaryDirectory(dir="/tmp") as pasta:
        checkout = Path(pasta).resolve()
        with tarfile.open(fileobj=io.BytesIO(arquivo), mode="r:") as pacote:
            pacote.extractall(checkout, filter="data")
        teste = suite.read_bytes()
        (checkout / "test_gerado.py").write_bytes(teste)
        ambiente = {
            "PATH": os.defpath, "HOME": str(checkout), "TMPDIR": str(checkout),
            "PYTHONPATH": str(checkout), "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        perfil = ('(version 1) (allow default) (deny network*) '
                  '(deny file-read* (subpath "/Users")) (deny file-write*) '
                  f'(allow file-write* (subpath "{checkout}") (literal "/dev/null"))')
        if Path("/usr/bin/sandbox-exec").exists():
            isolamento = ["/usr/bin/sandbox-exec", "-p", perfil]
        elif os.environ.get("EXECUTOR_LINUX") == "1":
            # Linux: rede bloqueada com namespace próprio (unshare -n).
            isolamento = ["unshare", "-n"]
        else:
            raise RuntimeError("O executor registrado usa o sandbox do macOS. "
                               "Em Linux, defina EXECUTOR_LINUX=1.")
        comando = isolamento + [
            python, "-B", "-m", "pytest", "-q",
            "--tb=short", "-p", "no:cacheprovider", "--junitxml=pytest.xml", "test_gerado.py",
        ]
        with log.open("x", encoding="utf-8") as destino:
            destino.write(f"Commit: {commit}\nSuíte SHA-256: {hashlib.sha256(teste).hexdigest()}\n")
            destino.flush()
            try:
                codigo = subprocess.run(comando, cwd=checkout, env=ambiente, stdout=destino,
                                        stderr=subprocess.STDOUT, timeout=60).returncode
            except subprocess.TimeoutExpired:
                codigo = "timeout"
            destino.write(f"\nCódigo de saída: {codigo}\n")
        casos = []
        relatorio = checkout / "pytest.xml"
        if relatorio.is_file():
            for no in ElementTree.parse(relatorio).iter("testcase"):
                resultado = next((n.tag for n in no if n.tag in ("failure", "error", "skipped")), "passed")
                casos.append({"nome": no.attrib["name"], "resultado": resultado})
        return {"codigo": codigo, "testes": casos}


def avaliar(arquivo, repositorio, python, logs):
    registro = json.loads(arquivo.read_text())
    caso = registro["caso"]
    fornecedor = arquivo.parent.parent.name
    tentativa = registro["tentativa"]
    dados = {"caso": caso, "fornecedor": fornecedor, "tentativa": tentativa,
             "extracao": registro["extracao"]}
    suite = arquivo.with_name("test_gerado.py")
    if registro["extracao"] == "extraida":
        for versao in ("defeituosa", "corrigida"):
            nome = f"{caso}-{fornecedor}-{tentativa}-{versao}.txt"
            dados[versao] = executar(repositorio, python, CASOS[caso][versao], suite, logs / nome)
    return dados


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("execucoes", type=Path)
    parser.add_argument("repositorio", type=Path)
    parser.add_argument("python", type=Path)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    python = str(args.python.absolute())
    repositorio = str(args.repositorio.absolute())
    logs = args.saida / "logs"
    logs.mkdir(parents=True)
    registros = sorted(args.execucoes.glob("*/*/*/resposta.json"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        tarefas = [pool.submit(avaliar, r, repositorio, python, logs) for r in registros]
        resultados = [t.result() for t in tarefas]
    (args.saida / "execucoes.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(resultados)} respostas avaliadas e {len(list(logs.glob('*.txt')))} execuções registradas.")


if __name__ == "__main__":
    main()
