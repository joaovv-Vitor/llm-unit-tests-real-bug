import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    ("ascii_bar", "expected_bar"),
    [
        (False, "██▌       "),
        (True, "##5       "),
    ],
)
def test_default_bar_renders_fractional_progress(ascii_bar, expected_bar):
    assert tqdm.format_meter(1, 4, 2, ascii=ascii_bar) == (
        f" 25%|{expected_bar}| 1/4 [00:02<00:06,  2.00s/it]"
    )


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (0, "  0%|          | 0/4 [00:00<?, ?it/s]"),
        (4, "100%|██████████| 4/4 [00:02<00:00,  2.00it/s]"),
    ],
)
def test_bar_at_start_and_completion(n, expected):
    assert tqdm.format_meter(n, 4, 0 if n == 0 else 2) == expected


@pytest.mark.parametrize("prefix", ["Download", "Download: "])
def test_zero_columns_shows_only_statistics(prefix):
    assert tqdm.format_meter(
        2, 8, 4, ncols=0, prefix=prefix, unit="file", postfix="cached"
    ) == "Download:  25% 2/8 [00:04<00:12,  2.00s/file, cached]"


@pytest.mark.parametrize("total", [None, 0, 2])
def test_missing_zero_or_exceeded_total_shows_basic_statistics(total):
    assert tqdm.format_meter(
        3, total, 2, prefix="Read", unit="row", postfix="cached"
    ) == "Read: 3row [00:02,  1.50row/s, cached]"


def test_manual_rate_controls_display_and_eta():
    assert tqdm.format_meter(4, 10, 2, ncols=0, rate=1) == (
        " 40% 4/10 [00:02<00:06,  1.00it/s]"
    )


def test_explicit_zero_rate_leaves_eta_unknown():
    assert tqdm.format_meter(4, 10, 2, ncols=0, rate=0) == (
        " 40% 4/10 [00:02<?, ?it/s]"
    )


@pytest.mark.parametrize(
    ("unit_divisor", "expected"),
    [
        (1000, "2.05k/4.10k"),
        (1024, "2.00k/4.00k"),
    ],
)
def test_si_scaling_respects_divisor_for_counts(unit_divisor, expected):
    assert tqdm.format_meter(
        2048,
        4096,
        2,
        unit_scale=True,
        unit_divisor=unit_divisor,
        bar_format="{n_fmt}/{total_fmt}",
    ) == expected


def test_numeric_scaling_applies_to_counts_and_manual_rate():
    assert tqdm.format_meter(
        2, 8, 4, ncols=0, unit_scale=2.5, rate=2, unit="B"
    ) == " 25% 5.0/20.0 [00:04<00:03,  5.00B/s]"


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        ("", "2/8 (25%) 4s/12s rows [batch 3]"),
        ("Read", "Read: 2/8 (25%) 4s/12s rows [batch 3]"),
    ],
)
def test_custom_format_uses_public_fields_and_extra_values(prefix, expected):
    assert tqdm.format_meter(
        2,
        8,
        4,
        prefix=prefix,
        unit="rows",
        bar_format=(
            "{desc}: {n}/{total} ({percentage:.0f}%) "
            "{elapsed_s:g}s/{remaining_s:g}s {unit} [batch {batch}]"
        ),
        batch=3,
    ) == expected


def test_custom_bar_uses_columns_left_after_surrounding_text():
    meter = tqdm.format_meter(
        3, 8, 2, ncols=6, ascii=True, bar_format="[{bar}]"
    )

    assert meter == "[#5  ]"
    assert len(meter) == 6
