import io

import pytest
from tqdm import tqdm


class IterableComShape:
    shape = (3, 2)

    def __len__(self):
        return 2

    def __iter__(self):
        return iter(("a", "b"))


def test_infere_total_de_iteravel_com_comprimento():
    itens = ["a", "b", "c"]
    saida = io.StringIO()

    with tqdm(itens, file=saida, bar_format="{n_fmt}/{total_fmt}") as barra:
        assert len(barra) == 3
        assert "0/3" in saida.getvalue()
        assert [item for item in barra] == itens

    assert "3/3" in saida.getvalue()


def test_total_explicito_controla_exibicao_com_iteravel_dimensionado():
    saida = io.StringIO()

    with tqdm(range(3), total=10, file=saida,
              bar_format="{n_fmt}/{total_fmt}") as barra:
        assert len(barra) == 3
        assert "0/10" in saida.getvalue()
        assert [item for item in barra] == [0, 1, 2]

    assert "3/10" in saida.getvalue()


def test_primeira_dimensao_do_shape_tem_prioridade_no_comprimento():
    with tqdm(IterableComShape(), total=8, file=io.StringIO()) as barra:
        assert len(barra) == 3
        assert [item for item in barra] == ["a", "b"]


def test_iteravel_sem_len_usa_total_explicito():
    itens = (item for item in ("a", "b"))

    with tqdm(itens, total=5, file=io.StringIO()) as barra:
        assert len(barra) == 5
        assert next(iter(barra)) == "a"
        assert [item for item in barra] == ["b"]


def test_iteravel_sem_comprimento_e_sem_total():
    itens = (item for item in (10, 20))

    with tqdm(itens, file=io.StringIO()) as barra:
        with pytest.raises(TypeError):
            len(barra)
        assert [item for item in barra] == [10, 20]


@pytest.mark.parametrize("total", [0, 5])
def test_sem_iteravel_len_retorna_total(total):
    with tqdm(total=total, file=io.StringIO()) as barra:
        assert len(barra) == total


def test_sem_iteravel_e_sem_total_len_levanta_type_error():
    with tqdm(file=io.StringIO()) as barra:
        with pytest.raises(TypeError):
            len(barra)


def test_iteravel_vazio_tem_comprimento_zero():
    saida = io.StringIO()

    with tqdm([], file=saida, bar_format="{n_fmt}/{total_fmt}") as barra:
        assert len(barra) == 0
        assert [item for item in barra] == []

    assert "0/0" in saida.getvalue()


def test_descricao_contador_inicial_e_formato_personalizado():
    saida = io.StringIO()

    with tqdm(total=10, initial=4, desc="Importação", file=saida,
              bar_format="{desc}: {n_fmt}/{total_fmt}") as barra:
        assert len(barra) == 10
        assert "Importação: 4/10" in saida.getvalue()


@pytest.mark.parametrize("disable", [True, None])
def test_barra_desativada_preserva_iteracao_sem_escrever(disable):
    saida = io.StringIO()

    with tqdm(range(3), disable=disable, file=saida) as barra:
        assert len(barra) == 3
        assert [item for item in barra] == [0, 1, 2]

    assert saida.getvalue() == ""


def test_disable_none_exibe_barra_em_terminal():
    class Terminal(io.StringIO):
        def isatty(self):
            return True

    saida = Terminal()

    with tqdm(range(2), disable=None, file=saida,
              bar_format="{n_fmt}/{total_fmt}") as barra:
        assert [item for item in barra] == [0, 1]

    assert "2/2" in saida.getvalue()


def test_argumento_desconhecido_levanta_key_error():
    with pytest.raises(KeyError, match="opcao_inexistente"):
        tqdm(range(1), file=io.StringIO(), opcao_inexistente=True)
