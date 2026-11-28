from io import StringIO

import pytest
from tqdm import tqdm


class IterableComShape:
    shape = (7, 2)

    def __iter__(self):
        return iter(("a", "b", "c"))

    def __len__(self):
        return 3


@pytest.mark.parametrize("total", [0, 5])
def test_len_sem_iteravel_retorna_total_explicito(total):
    with tqdm(total=total, file=StringIO()) as barra:
        assert len(barra) == total


def test_len_sem_iteravel_e_sem_total_levanta_type_error():
    with tqdm(file=StringIO()) as barra:
        with pytest.raises(TypeError):
            len(barra)


@pytest.mark.parametrize("itens", [[], ["a", "b", "c"]])
def test_len_usa_comprimento_do_iteravel(itens):
    with tqdm(itens, file=StringIO()) as barra:
        assert len(barra) == len(itens)


def test_len_prefere_comprimento_do_iteravel_ao_total_explicito():
    itens = ["a", "b", "c"]

    with tqdm(itens, total=10, file=StringIO()) as barra:
        assert len(barra) == 3


@pytest.mark.parametrize("total", [None, 10])
def test_len_prefere_primeira_dimensao_de_shape(total):
    with tqdm(IterableComShape(), total=total, file=StringIO()) as barra:
        assert len(barra) == 7


def test_len_usa_total_explicito_quando_iteravel_nao_tem_len():
    itens = (item for item in ("a", "b", "c"))

    with tqdm(itens, total=8, file=StringIO()) as barra:
        assert len(barra) == 8
        assert list(barra) == ["a", "b", "c"]


def test_len_de_gerador_sem_total_levanta_type_error_sem_consumir_itens():
    itens = (item for item in ("a", "b", "c"))

    with tqdm(itens, file=StringIO()) as barra:
        with pytest.raises(TypeError):
            len(barra)
        assert [item for item in barra] == ["a", "b", "c"]


def test_len_permanece_constante_durante_iteracao():
    with tqdm(["a", "b", "c"], file=StringIO()) as barra:
        iterador = iter(barra)
        assert next(iterador) == "a"
        assert len(barra) == 3
        assert list(iterador) == ["b", "c"]


def test_saida_mostra_contador_inicial_e_final():
    saida = StringIO()

    with tqdm(
        ["a", "b"],
        total=5,
        initial=3,
        desc="Processando",
        bar_format="{desc} {n_fmt}/{total_fmt}",
        file=saida,
        leave=True,
    ) as barra:
        assert "Processando 3/5" in saida.getvalue()
        assert list(barra) == ["a", "b"]

    assert saida.getvalue().rstrip().endswith("Processando 5/5")


@pytest.mark.parametrize("disable", [True, None], ids=["explicito", "nao_tty"])
def test_barra_desabilitada_preserva_iteracao_e_nao_escreve(disable):
    saida = StringIO()
    itens = ["a", "b", "c"]

    with tqdm(itens, file=saida, disable=disable) as barra:
        assert len(barra) == 3
        assert list(barra) == itens

    assert saida.getvalue() == ""
