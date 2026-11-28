import pytest
from tqdm import tqdm


def test_default_meter_shows_progress_elapsed_time_and_eta():
    result = tqdm.format_meter(5, 10, 2, ascii=True)

    assert result == " 50%|#####     | 5/10 [00:02<00:02,  2.50it/s]"


@pytest.mark.parametrize(
    ("options", "expected"),
    [
        ({}, "█████     "),
        ({"ascii": True}, "#####     "),
        ({"ascii": " .#"}, "#####     "),
    ],
)
def test_default_bar_has_ten_columns_and_uses_requested_charset(options, expected):
    assert tqdm.format_meter(5, 10, 2, bar_format="{bar}", **options) == expected


def test_partial_ascii_cell_represents_fractional_progress():
    assert tqdm.format_meter(1, 4, 2, ascii=True, bar_format="{bar}") == "##5       "


@pytest.mark.parametrize("prefix", ["Baixando", "Baixando: "])
def test_known_total_prefix_has_one_colon(prefix):
    result = tqdm.format_meter(5, 10, 2, prefix=prefix, ncols=0)

    assert result == "Baixando:  50% 5/10 [00:02<00:02,  2.50it/s]"


def test_zero_width_omits_bar_even_with_custom_format():
    result = tqdm.format_meter(5, 10, 2, ncols=0, bar_format="custom {bar}")

    assert result == " 50% 5/10 [00:02<00:02,  2.50it/s]"


def test_bar_width_accounts_for_surrounding_text():
    result = tqdm.format_meter(
        1, 2, 1, ncols=10, ascii=True, bar_format="A|{bar}|Z"
    )

    assert result == "A|###   |Z"
    assert len(result) == 10


def test_width_trims_output_when_surrounding_text_exceeds_it():
    result = tqdm.format_meter(
        1, 2, 1, ncols=5, ascii=True, bar_format="abcdef{bar}tail"
    )

    assert result == "abcde"


def test_width_counts_wide_characters_by_display_columns():
    result = tqdm.format_meter(
        1, 2, 1, ncols=8, ascii=True, bar_format="界|{bar}|"
    )

    assert result == "界|##  |"


@pytest.mark.parametrize("total", [None, 0])
def test_missing_or_zero_total_shows_basic_statistics(total):
    result = tqdm.format_meter(
        4, total, 2, prefix="Leitura", unit="B", postfix="cache"
    )

    assert result == "Leitura: 4B [00:02,  2.00B/s, cache]"


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (10, "10|100"),
        (10.49, "10|105"),
        (10.5, "?|0"),
        (11, "?|0"),
    ],
)
def test_total_is_discarded_at_half_iteration_overrun(n, expected):
    result = tqdm.format_meter(
        n, 10, 2, bar_format="{total_fmt}|{percentage:.0f}"
    )

    assert result == expected


@pytest.mark.parametrize(
    ("ncols", "expected"),
    [(None, "[          ] 0% ?"), (10, "[   ] 0% ?")],
)
def test_custom_bar_is_blank_when_total_is_unknown(ncols, expected):
    result = tqdm.format_meter(
        4,
        None,
        2,
        ncols=ncols,
        ascii=True,
        bar_format="[{bar}] {percentage:.0f}% {total_fmt}",
    )

    assert result == expected


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [("", "3/4"), ("Leitura", "Leitura: 3/4")],
)
def test_custom_format_removes_colon_after_empty_description(prefix, expected):
    result = tqdm.format_meter(
        3, 4, 2, prefix=prefix, bar_format="{desc}: {n_fmt}/{total_fmt}"
    )

    assert result == expected


def test_custom_format_exposes_raw_values_and_extra_fields():
    result = tqdm.format_meter(
        2,
        10,
        1.5,
        rate=4,
        bar_format="{stage} {n}/{total} {elapsed_s:.1f}s {remaining_s:.1f}s",
        stage="parse",
    )

    assert result == "parse 2/10 1.5s 2.0s"


def test_explicit_rate_overrides_average_and_controls_eta():
    result = tqdm.format_meter(
        2, 10, 4, rate=2, unit="B", bar_format="{rate_fmt}|{remaining}"
    )

    assert result == " 2.00B/s|00:04"


@pytest.mark.parametrize(
    ("rate", "expected"),
    [
        (0.5, " 2.00s/it| 0.50it/s| 2.00s/it"),
        (1, " 1.00it/s| 1.00it/s| 1.00s/it"),
        (2, " 2.00it/s| 2.00it/s| 0.50s/it"),
    ],
)
def test_rate_uses_inverse_display_below_one_iteration_per_second(rate, expected):
    result = tqdm.format_meter(
        2,
        10,
        2,
        rate=rate,
        bar_format="{rate_fmt}|{rate_noinv_fmt}|{rate_inv_fmt}",
    )

    assert result == expected


@pytest.mark.parametrize(
    ("n", "elapsed", "rate"),
    [(3, 0, None), (0, 2, None), (3, 2, 0)],
)
def test_unavailable_or_zero_rate_leaves_eta_unknown(n, elapsed, rate):
    result = tqdm.format_meter(
        n, 10, elapsed, rate=rate, bar_format="{rate_fmt}|{remaining}"
    )

    assert result == "?it/s|?"


def test_manual_rate_can_produce_eta_at_zero_elapsed_time():
    result = tqdm.format_meter(
        2, 10, 0, rate=2, bar_format="{elapsed}|{remaining}|{rate_fmt}"
    )

    assert result == "00:00|00:04| 2.00it/s"


@pytest.mark.parametrize(
    ("postfix", "expected"),
    [(None, "2"), ("", "2"), ("cache", "2, cache"), (7, "27")],
)
def test_postfix_handling(postfix, expected):
    result = tqdm.format_meter(
        2, 10, 1, postfix=postfix, bar_format="{n_fmt}{postfix}"
    )

    assert result == expected


@pytest.mark.parametrize("unit_scale", [True, 1])
@pytest.mark.parametrize(
    ("unit_divisor", "expected"),
    [(1000, "1.02k/2.05k"), (1024, "1.00k/2.00k")],
)
def test_si_scaling_respects_divisor_for_counts(unit_scale, unit_divisor, expected):
    result = tqdm.format_meter(
        1024,
        2048,
        1,
        unit_scale=unit_scale,
        unit_divisor=unit_divisor,
        bar_format="{n_fmt}/{total_fmt}",
    )

    assert result == expected


def test_numeric_scale_applies_to_counts_and_explicit_rate():
    result = tqdm.format_meter(
        2,
        10,
        4,
        unit_scale=3,
        rate=2,
        bar_format="{n_fmt}/{total_fmt}|{rate_fmt}|{percentage:.0f}%|{remaining}",
    )

    assert result == "6/30| 6.00it/s|20%|00:04"
