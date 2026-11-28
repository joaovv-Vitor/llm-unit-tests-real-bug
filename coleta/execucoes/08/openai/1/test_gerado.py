import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    "ascii_mode, filled_bar",
    [
        pytest.param(True, "##5" + " " * 7, id="ascii"),
        pytest.param(False, "██▌" + " " * 7, id="unicode"),
    ],
)
def test_default_bar_shows_fractional_progress(ascii_mode, filled_bar):
    result = tqdm.format_meter(5, 20, 2, ascii=ascii_mode)

    assert result == f" 25%|{filled_bar}| 5/20 [00:02<00:06,  2.50it/s]"


@pytest.mark.parametrize(
    "n, percentage, bar, elapsed, remaining, speed",
    [
        pytest.param(0, "  0%", " " * 10, 0, "?", "?it/s", id="start"),
        pytest.param(10, "100%", "#" * 10, 5, "00:00", " 2.00it/s", id="complete"),
    ],
)
def test_bar_at_start_and_completion(n, percentage, bar, elapsed, remaining, speed):
    result = tqdm.format_meter(n, 10, elapsed, ascii=True)

    assert result == (
        f"{percentage}|{bar}| {n}/10 [00:{elapsed:02d}<{remaining}, {speed}]"
    )


def test_ncols_includes_prefix_and_statistics():
    left = "Carga:  50%|"
    right = "| 5/10 [00:05<00:05,  1.00it/s]"
    width = len(left) + 6 + len(right)

    result = tqdm.format_meter(5, 10, 5, ncols=width, prefix="Carga: ", ascii=True)

    assert len(result) == width
    assert result == left + "###   " + right


def test_zero_columns_displays_only_statistics():
    result = tqdm.format_meter(5, 10, 5, ncols=0, prefix="Carga: ", ascii=True)

    assert result == "Carga:  50% 5/10 [00:05<00:05,  1.00it/s]"


@pytest.mark.parametrize("total", [None, 0, 4], ids=["unknown", "zero", "exceeded"])
def test_unusable_total_displays_count_and_rate_only(total):
    result = tqdm.format_meter(5, total, 2, prefix="Carga: ", unit="item")

    assert result == "Carga: 5item [00:02,  2.50item/s]"


def test_manual_rate_overrides_average_and_sets_eta():
    result = tqdm.format_meter(10, 30, 5, ncols=0, unit="item", rate=4)

    assert result == " 33% 10/30 [00:05<00:05,  4.00item/s]"


def test_slow_rate_is_displayed_as_seconds_per_iteration():
    result = tqdm.format_meter(2, 6, 4, ncols=0, unit="item")

    assert result == " 33% 2/6 [00:04<00:08,  2.00s/item]"


def test_zero_elapsed_without_manual_rate_leaves_rate_and_eta_unknown():
    result = tqdm.format_meter(2, 6, 0, ncols=0)

    assert result == " 33% 2/6 [00:00<?, ?it/s]"


def test_unit_scale_applies_to_counts_and_rate():
    result = tqdm.format_meter(1500, 3000, 1, ncols=0, unit="B", unit_scale=True)

    assert result.replace("K", "k") == " 50% 1.50k/3.00k [00:01<00:01, 1.50kB/s]"


def test_custom_format_without_bar_interpolates_progress_fields():
    result = tqdm.format_meter(
        3,
        8,
        3,
        prefix="Carga: ",
        bar_format="{desc}{n}/{total} ({percentage:.1f}%) {elapsed} + {remaining}",
    )

    assert result == "Carga: 3/8 (37.5%) 00:03 + 00:05"


def test_custom_format_sizes_bar_between_formatted_fields():
    result = tqdm.format_meter(
        5, 10, 5, ncols=12, ascii=True, bar_format="[{bar}] {n}"
    )

    assert result == "[####    ] 5"
