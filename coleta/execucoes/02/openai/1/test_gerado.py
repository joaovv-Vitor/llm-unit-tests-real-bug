import re
import unicodedata

import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    "options, expected",
    [
        ({}, " 50%|█████     | 5/10 [00:02<00:02,  2.50it/s]"),
        ({"ascii": True}, " 50%|#####     | 5/10 [00:02<00:02,  2.50it/s]"),
        ({"ascii": " .#"}, " 50%|#####     | 5/10 [00:02<00:02,  2.50it/s]"),
        ({"ncols": 0}, " 50% 5/10 [00:02<00:02,  2.50it/s]"),
        (
            {"ncols": 0, "prefix": "Carga", "postfix": "lote 1"},
            "Carga:  50% 5/10 [00:02<00:02,  2.50it/s, lote 1]",
        ),
        (
            {"ncols": 0, "prefix": "Carga: ", "bar_format": "{n}"},
            "Carga:  50% 5/10 [00:02<00:02,  2.50it/s]",
        ),
    ],
)
def test_formatacao_padrao_e_sem_barra(options, expected):
    assert tqdm.format_meter(5, 10, 2, **options) == expected


@pytest.mark.parametrize(
    "ascii_option, expected",
    [(False, "█▌        "), (True, "#5        "), (" .#", "#.        ")],
)
def test_preenchimento_fracionario(ascii_option, expected):
    assert (
        tqdm.format_meter(3, 20, 1, ascii=ascii_option, bar_format="{bar}")
        == expected
    )


@pytest.mark.parametrize(
    "n, expected", [(0, " " * 10), (10, "#" * 10)]
)
def test_barra_vazia_e_completa(n, expected):
    assert tqdm.format_meter(n, 10, 1, ascii=True, bar_format="{bar}") == expected


@pytest.mark.parametrize(
    "total, n, expected",
    [
        (None, 5, "Carga: 5it [00:02,  2.50it/s, lote 1]"),
        (0, 5, "Carga: 5it [00:02,  2.50it/s, lote 1]"),
        (10, 10.5, "Carga: 10.5it [00:02,  5.25it/s, lote 1]"),
    ],
)
def test_sem_total_util_mostra_apenas_estatisticas(total, n, expected):
    assert (
        tqdm.format_meter(n, total, 2, prefix="Carga", postfix="lote 1")
        == expected
    )


@pytest.mark.parametrize(
    "n, expected", [(10.49, "10|104.9"), (10.5, "?|0.0")]
)
def test_tolerancia_ao_exceder_o_total(n, expected):
    assert (
        tqdm.format_meter(n, 10, 1, bar_format="{total_fmt}|{percentage:.1f}")
        == expected
    )


@pytest.mark.parametrize(
    "n, elapsed, rate, expected",
    [
        (4, 2, None, "00:02|00:03| 2.00item/s"),
        (4, 2, 4, "00:02|00:01| 4.00item/s"),
        (4, 2, 0.5, "00:02|00:12| 2.00s/item"),
        (4, 2, 1, "00:02|00:06| 1.00item/s"),
        (4, 2, 0, "00:02|?|?item/s"),
        (4, 0, None, "00:00|?|?item/s"),
        (0, 2, None, "00:02|?|?item/s"),
        (4, 0, 2, "00:00|00:03| 2.00item/s"),
        (4, 3661, 1, "1:01:01|00:06| 1.00item/s"),
    ],
)
def test_taxa_e_tempo_restante(n, elapsed, rate, expected):
    assert (
        tqdm.format_meter(
            n, 10, elapsed, rate=rate, unit="item",
            bar_format="{elapsed}|{remaining}|{rate_fmt}",
        )
        == expected
    )


@pytest.mark.parametrize(
    "scale, divisor, expected",
    [
        (False, 1024, "1024/2048| 2.00B/s"),
        (True, 1000, "1.02k/2.05k|2.00B/s"),
        (1, 1024, "1.00k/2.00k|2.00B/s"),
        (2, 1000, "2048/4096| 4.00B/s"),
        (0.5, 1000, "512.0/1024.0| 1.00B/s"),
    ],
)
def test_escala_dos_contadores_e_da_taxa(scale, divisor, expected):
    assert (
        tqdm.format_meter(
            1024, 2048, 1, rate=2, unit="B", unit_scale=scale,
            unit_divisor=divisor, bar_format="{n_fmt}/{total_fmt}|{rate_fmt}",
        )
        == expected
    )


@pytest.mark.parametrize(
    "prefix, expected",
    [("", "5/10 (50%) | lote A"), ("Carga", "Carga: 5/10 (50%) | lote A")],
)
def test_formato_personalizado_com_campo_extra(prefix, expected):
    assert (
        tqdm.format_meter(
            5, 10, 2, prefix=prefix, lote="A",
            bar_format="{desc}: {n}/{total} ({percentage:.0f}%) | lote {lote}",
        )
        == expected
    )


def test_formato_personalizado_sem_total_tem_barra_em_branco():
    assert (
        tqdm.format_meter(
            5, None, 2, ascii=True, ncols=12,
            bar_format="[{bar}] {n_fmt}/{total_fmt} {percentage:.0f}%",
        )
        == "[    ] 5/? 0%"
    )


@pytest.mark.parametrize(
    "postfix, expected",
    [(None, ""), ("", ""), ("lote 1", ", lote 1"), (7, "7")],
)
def test_postfix_aceita_strings_e_outros_valores(postfix, expected):
    assert tqdm.format_meter(1, 2, 1, bar_format="{postfix}", postfix=postfix) == expected


@pytest.mark.parametrize("ncols, expected", [(10, "[####    ]"), (1, "[")])
def test_barra_se_ajusta_a_largura_disponivel(ncols, expected):
    assert (
        tqdm.format_meter(5, 10, 2, ascii=True, ncols=ncols, bar_format="[{bar}]")
        == expected
    )


def test_largura_visual_ignora_ansi_e_conta_caracteres_largos():
    red = "\x1b[31m"
    reset = "\x1b[0m"
    result = tqdm.format_meter(
        10, 10, 1, ascii=True, ncols=8, prefix=f"{red}界{reset}",
        bar_format="{desc}[{bar}]",
    )

    visible = re.sub(r"\x1b\[[0-9;]*m", "", result)
    assert result.startswith(f"{red}界{reset}")
    assert visible == "界[####]"
    assert sum(
        2 if unicodedata.east_asian_width(char) in {"F", "W"} else 1
        for char in visible
    ) == 8


def test_truncamento_preserva_o_reset_ansi():
    red = "\x1b[31m"
    reset = "\x1b[0m"
    result = tqdm.format_meter(
        10, 10, 1, ascii=True, ncols=3, prefix=f"{red}界AAAA{reset}",
        bar_format="{desc}[{bar}]",
    )

    assert result == f"{red}界A{reset}"
