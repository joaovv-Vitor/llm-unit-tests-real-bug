import re
from io import StringIO

import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    ("number", "suffix", "expected"),
    [
        (1.25, "", "1.25"),
        (12.34, "", "12.3"),
        (123.4, "B", "123B"),
        (999, "", "999"),
        (1_000, "B", "1.00kB"),
        (1_250_000, "B", "1.25MB"),
        (-1_250_000, "B", "-1.25MB"),
        (10**24, "B", "1.0YB"),
    ],
)
def test_format_sizeof(number, suffix, expected):
    result = tqdm.format_sizeof(number, suffix)
    assert result.replace("K", "k") == expected


@pytest.mark.parametrize(
    ("ascii_bar", "expected_bar"),
    [
        (True, "##5       "),
        (False, "██▌       "),
    ],
)
def test_format_meter_renderiza_barra_parcial(ascii_bar, expected_bar):
    result = tqdm.format_meter(1, 4, 2, ascii=ascii_bar, unit="B")

    assert result == f" 25%|{expected_bar}| 1/4 [00:02<00:06,  0.50B/s]"


def test_format_meter_respeita_largura():
    args = (1, 4, 2)
    default = tqdm.format_meter(*args, ascii=True)
    width = len(default) - 6

    result = tqdm.format_meter(*args, ncols=width, ascii=True)

    assert len(result) == width
    assert result == default.replace("##5       ", "#   ")


def test_format_meter_com_largura_zero_exibe_apenas_estatisticas():
    result = tqdm.format_meter(1, 4, 2, ncols=0, ascii=True)

    assert result.lstrip().startswith("25%")
    assert "1/4 [00:02<00:06," in result
    assert "#" not in result
    assert "|" not in result


@pytest.mark.parametrize("total", [None, 0, 2])
def test_format_meter_sem_total_valido_omite_previsao(total):
    result = tqdm.format_meter(3, total, 3, ascii=True, unit="B")

    assert result == "3B [00:03,  1.00B/s]"


def test_format_meter_sem_tempo_exibe_taxa_e_previsao_desconhecidas():
    result = tqdm.format_meter(0, 4, 0, ascii=True)

    assert result == "  0%|          | 0/4 [00:00<?, ?it/s]"


def test_format_meter_escala_contadores_e_taxa():
    result = tqdm.format_meter(
        1_000, 2_000_000, 1, ncols=0, unit="B", unit_scale=True
    )

    assert re.search(r"1\.00[kK]/2\.00M\b", result)
    assert re.search(r"1\.00[kK]B/s\]$", result)


@pytest.mark.parametrize(
    ("make_iterable", "expected_total"),
    [
        (lambda: [3, 1, 3], 3),
        (lambda: (value for value in [3, 1, 3]), None),
    ],
)
def test_iteracao_preserva_elementos_e_infere_total_quando_possivel(
    make_iterable, expected_total
):
    stream = StringIO()
    bar = tqdm(make_iterable(), file=stream, ascii=True, leave=True)
    try:
        assert bar.total == expected_total
        if expected_total is not None:
            assert len(bar) == expected_total
        assert [value for value in bar] == [3, 1, 3]
    finally:
        bar.close()

    if expected_total is None:
        assert "3it [" in stream.getvalue()
        assert "%" not in stream.getvalue()
    else:
        assert "100%" in stream.getvalue()
        assert "3/3" in stream.getvalue()


def test_total_explicito_prevalece_sobre_tamanho_do_iteravel():
    bar = tqdm([1, 2], total=5, file=StringIO(), disable=True)
    try:
        assert bar.total == 5
        assert [value for value in bar] == [1, 2]
    finally:
        bar.close()


def test_update_acumula_incrementos_e_exibe_progresso():
    stream = StringIO()
    bar = tqdm(
        total=4,
        desc="Copia",
        unit="B",
        file=stream,
        ascii=True,
        leave=True,
        mininterval=0,
        miniters=1,
    )
    try:
        assert bar.n == 0
        assert "Copia:" in stream.getvalue()
        assert "0/4" in stream.getvalue()

        bar.update()
        assert bar.n == 1
        assert "25%" in stream.getvalue()
        assert "1/4" in stream.getvalue()

        bar.update(3)
        assert bar.n == 4
        assert "100%" in stream.getvalue()
        assert "4/4" in stream.getvalue()
        assert "B/s" in stream.getvalue()
    finally:
        bar.close()


def test_update_respeita_miniters_sem_perder_incrementos():
    stream = StringIO()
    bar = tqdm(
        total=4, file=stream, ascii=True, mininterval=0, miniters=2
    )
    try:
        initial_output = stream.getvalue()

        bar.update()
        assert bar.n == 1
        assert stream.getvalue() == initial_output

        bar.update()
        assert bar.n == 2
        assert "50%" in stream.getvalue()[len(initial_output):]
    finally:
        bar.close()


def test_disable_suprime_saida_e_atualizacao_manual():
    stream = StringIO()
    bar = tqdm(total=3, file=stream, disable=True)
    try:
        bar.update(2)
        assert bar.n == 0
    finally:
        bar.close()

    assert stream.getvalue() == ""
