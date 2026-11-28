import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    ("n", "expected_bar"),
    [
        (0, " " * 10),
        (1, "5" + " " * 9),
        (5, "##5" + " " * 7),
        (20, "#" * 10),
    ],
)
def test_format_meter_ascii_bar(n, expected_bar):
    result = tqdm.format_meter(n, 20, 10, ascii=True, rate=2)

    percentage, bar, _ = result.split("|")
    assert percentage == f"{n / 20:3.0%}"
    assert bar == expected_bar


def test_format_meter_uses_unicode_by_default():
    result = tqdm.format_meter(5, 20, 10, rate=2)

    _, bar, _ = result.split("|")
    assert bar == "██▌" + " " * 7


@pytest.mark.parametrize(
    ("rate", "expected"),
    [
        (None, " 50%|#####     | 4/8 [00:02<00:02,  2.00it/s]"),
        (1, " 50%|#####     | 4/8 [00:02<00:04,  1.00it/s]"),
        (0.5, " 50%|#####     | 4/8 [00:02<00:08,  2.00s/it]"),
    ],
)
def test_format_meter_rate_and_eta(rate, expected):
    assert tqdm.format_meter(4, 8, 2, ascii=True, rate=rate) == expected


def test_format_meter_reports_unknown_rate_and_eta_without_elapsed_time():
    result = tqdm.format_meter(0, 8, 0, ascii=True)

    assert result == "  0%|          | 0/8 [00:00<?, ?it/s]"


@pytest.mark.parametrize("total", [None, 0, 3])
def test_format_meter_shows_basic_stats_without_a_valid_total(total):
    result = tqdm.format_meter(
        4, total, 2, prefix="Cópia: ", unit="B", ascii=True
    )

    assert result == "Cópia: 4B [00:02,  2.00B/s]"


def test_format_meter_omits_bar_when_ncols_is_zero():
    result = tqdm.format_meter(
        4, 8, 2, ncols=0, prefix="Cópia: ", unit="B", ascii=True
    )

    assert result == "Cópia:  50% 4/8 [00:02<00:02,  2.00B/s]"


def test_format_meter_fits_bar_into_available_width():
    result = tqdm.format_meter(
        4, 8, 2, ncols=44, prefix="Job: ", ascii=True
    )

    assert len(result) == 44
    assert result == "Job:  50%|####5    | 4/8 [00:02<00:02,  2.00it/s]"


def test_format_meter_keeps_at_least_one_bar_character():
    result = tqdm.format_meter(4, 8, 2, ncols=1, ascii=True)

    assert result == " 50%|5| 4/8 [00:02<00:02,  2.00it/s]"


def test_format_meter_scales_counts_and_rate():
    result = tqdm.format_meter(
        1500, 3_000_000, 1, unit="B", unit_scale=True,
        bar_format="{n_fmt}/{total_fmt} {rate_fmt}",
    )

    assert result == "1.50k/3.00M 1.50kB/s"


def test_format_meter_exposes_stats_to_custom_format():
    result = tqdm.format_meter(
        3, 8, 2, prefix="Job", unit="B", rate=0.5,
        bar_format=(
            "{desc} {n}/{total} {percentage:.1f}% "
            "{elapsed}/{remaining} {rate:.2f} {rate_noinv:.2f} {rate_fmt}"
        ),
    )

    assert result == "Job 3/8 37.5% 00:02/00:10 2.00 0.50  2.00s/B"


def test_format_meter_fits_custom_bar_between_formatted_fields():
    result = tqdm.format_meter(
        4, 8, 2, ncols=12, ascii=True, bar_format="{n}[{bar}]{total}"
    )

    assert result == "4[####    ]8"
