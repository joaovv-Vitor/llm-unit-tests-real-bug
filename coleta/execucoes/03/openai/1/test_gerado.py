from io import BytesIO, StringIO

import pytest
from tqdm import tqdm


class IterableComShape:
    shape = (5, 2)

    def __iter__(self):
        return iter(("a", "b"))

    def __len__(self):
        return 2


@pytest.mark.parametrize("disable", [False, True])
def test_len_de_barra_manual_retorna_total(disable):
    with tqdm(total=7, initial=2, file=StringIO(), disable=disable) as barra:
        assert len(barra) == 7


def test_len_de_iteravel_usa_seu_comprimento_mesmo_com_total_explicito():
    with tqdm(["a", "b", "c"], total=10, file=StringIO()) as barra:
        assert len(barra) == 3


def test_len_prioriza_primeira_dimensao_de_shape():
    dados = IterableComShape()

    with tqdm(dados, total=9, file=StringIO()) as barra:
        assert len(barra) == 5
        assert tuple(barra) == ("a", "b")


def test_len_de_gerador_com_total_explicito():
    dados = (valor for valor in range(3))

    with tqdm(dados, total=3, file=StringIO()) as barra:
        assert len(barra) == 3
        assert tuple(barra) == (0, 1, 2)


@pytest.mark.parametrize("total", [None, float("inf")], ids=["omitido", "infinito"])
def test_len_de_barra_manual_com_total_desconhecido_gera_typeerror(total):
    with tqdm(total=total, file=StringIO()) as barra:
        with pytest.raises(TypeError):
            len(barra)


@pytest.mark.parametrize("total", [None, float("inf")], ids=["omitido", "infinito"])
def test_gerador_com_total_desconhecido_exibe_apenas_estatisticas(total):
    saida = StringIO()
    dados = (valor for valor in ("x", "y"))

    with tqdm(dados, total=total, file=saida, ascii=True) as barra:
        with pytest.raises(TypeError):
            len(barra)
        assert tuple(barra) == ("x", "y")

    texto = saida.getvalue()
    assert "2it [" in texto
    assert "%" not in texto
    assert "|" not in texto


@pytest.mark.parametrize(
    "opcoes",
    [{}, {"total": 5}],
    ids=["total-inferido", "total-explicito"],
)
def test_iteracao_preserva_valores_e_exibe_total(opcoes):
    saida = StringIO()
    dados = ["a", None, "a"]

    with tqdm(dados, file=saida, ascii=True, **opcoes) as barra:
        assert list(barra) == dados

    total_esperado = opcoes.get("total", len(dados))
    assert f"3/{total_esperado} [" in saida.getvalue()


@pytest.mark.parametrize("disable", [True, None], ids=["explicito", "sem-tty"])
def test_barra_desabilitada_preserva_iteracao_sem_escrever(disable):
    saida = StringIO()
    assert not saida.isatty()

    with tqdm([1, 2], file=saida, disable=disable) as barra:
        assert len(barra) == 2
        assert list(barra) == [1, 2]

    assert saida.getvalue() == ""


def test_formato_personalizado_exibe_descricao_contador_inicial_e_unidade():
    saida = StringIO()

    with tqdm(
        total=8,
        initial=3,
        desc="Processando",
        unit="arq",
        bar_format="{desc} {n}/{total} {unit}",
        file=saida,
    ):
        assert saida.getvalue().strip() == "Processando 3/8 arq"

    assert saida.getvalue().endswith("\n")


def test_ncols_zero_exibe_contagem_sem_medidor():
    saida = StringIO()

    with tqdm(total=4, initial=1, ncols=0, file=saida, ascii=True):
        texto = saida.getvalue()
        assert "1/4 [" in texto
        assert "|" not in texto


def test_leave_false_limpa_a_linha_ao_sair():
    saida = StringIO()

    with tqdm(
        total=3,
        initial=1,
        desc="Lendo",
        bar_format="{desc} {n}/{total}",
        leave=False,
        file=saida,
    ):
        renderizacao = saida.getvalue()
        assert renderizacao.strip() == "Lendo 1/3"

    encerramento = saida.getvalue()[len(renderizacao):]
    assert encerramento.endswith("\r")
    assert encerramento.count(" ") >= len("Lendo 1/3")
    assert encerramento.strip() == ""


def test_write_bytes_escreve_descricao_em_utf8():
    saida = BytesIO()

    with tqdm(
        total=2,
        desc="Café",
        bar_format="{desc} {n}/{total}",
        file=saida,
        write_bytes=True,
        ascii=True,
    ):
        assert saida.getvalue().strip() == "Café 0/2".encode("utf-8")


def test_argumento_desconhecido_gera_keyerror():
    with pytest.raises(KeyError, match="opcao_inexistente"):
        tqdm(file=StringIO(), opcao_inexistente=True)
