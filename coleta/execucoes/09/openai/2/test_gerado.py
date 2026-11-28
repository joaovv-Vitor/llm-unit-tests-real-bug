from io import StringIO

import pytest
from tqdm import tqdm


@pytest.mark.parametrize(
    ("number", "suffix", "expected"),
    [
        (1, "", "1.00"),
        (9.5, "B", "9.50B"),
        (10, "B", "10.0B"),
        (100, "B", "100B"),
        (999, "B", "999B"),
        (1000, "B", "1.00kB"),
        (1500, "B", "1.50kB"),
        (-1250, "B", "-1.25kB"),
        (10**6, "B", "1.00MB"),
        (10**24, "B", "1.0YB"),
    ],
)
def test_format_sizeof(number, suffix, expected):
    # Versões da biblioteca usam K ou k para o prefixo quilo.
    assert tqdm.format_sizeof(number, suffix).replace("K", "k") == expected


@pytest.mark.parametrize(
    ("ascii_mode", "expected_bar"),
    [(True, "##5       "), (False, "██▌       ")],
)
def test_format_meter_renders_fractional_progress(ascii_mode, expected_bar):
    meter = tqdm.format_meter(1, 4, 2, ascii=ascii_mode, unit="item")

    assert meter == f" 25%|{expected_bar}| 1/4 [00:02<00:06,  2.00s/item]"


def test_format_meter_respects_requested_width():
    meter = tqdm.format_meter(5, 10, 5, ncols=46, ascii=True)
    percentage, bar, stats = meter.split("|")

    assert len(meter) == 46
    assert percentage.strip() == "50%"
    assert bar.startswith("#")
    assert bar.endswith(" ")
    assert stats.startswith(" 5/10 [00:05<00:05,")


def test_format_meter_with_zero_columns_shows_only_statistics():
    meter = tqdm.format_meter(2, 4, 2, ncols=0, ascii=True)

    assert meter == " 50% 2/4 [00:02<00:02,  1.00it/s]"


@pytest.mark.parametrize("total", [None, 0, 2])
def test_format_meter_without_usable_total_omits_percentage_and_eta(total):
    meter = tqdm.format_meter(3, total, 2, unit="item")

    assert meter == "3item [00:02,  1.50item/s]"


def test_format_meter_before_first_update_uses_unknown_rate_and_eta():
    meter = tqdm.format_meter(0, 4, 0, ncols=0)

    assert meter == "  0% 0/4 [00:00<?, ?it/s]"


def test_format_meter_scales_count_total_and_rate():
    meter = tqdm.format_meter(
        2000, 4000, 2, ncols=0, unit="B", unit_scale=True
    )

    assert meter.replace("K", "k") == " 50% 2.00k/4.00k [00:02<00:02, 1.00kB/s]"


def test_iteration_preserves_items_and_infers_total():
    items = ["alfa", "beta", "gama"]
    output = StringIO()
    progress = tqdm(items, desc="Processando", file=output, leave=True, ncols=0)
    try:
        assert len(progress) == len(items)
        assert progress.total == len(items)
        assert list(progress) == items
    finally:
        progress.close()

    assert progress.n == len(items)
    assert "Processando:" in output.getvalue()
    assert "100% 3/3" in output.getvalue()


def test_generator_without_explicit_total_shows_only_statistics():
    output = StringIO()
    progress = tqdm(
        (item for item in range(3)),
        file=output,
        leave=True,
        ncols=0,
        unit="item",
    )
    try:
        assert progress.total is None
        assert list(progress) == [0, 1, 2]
    finally:
        progress.close()

    rendered = output.getvalue()
    assert "3item [" in rendered
    assert "%" not in rendered
    assert "<" not in rendered


def test_manual_updates_accumulate_and_refresh_at_miniters():
    output = StringIO()
    progress = tqdm(
        total=5, file=output, leave=True, ncols=0, miniters=3, mininterval=0
    )
    try:
        initial_output = output.getvalue()
        assert "0% 0/5" in initial_output

        progress.update()
        assert progress.n == 1
        assert output.getvalue() == initial_output

        progress.update(2)
        assert progress.n == 3
        assert "60% 3/5" in output.getvalue()

        progress.update(2)
        assert progress.n == 5
    finally:
        progress.close()

    assert "100% 5/5" in output.getvalue()


def test_disabled_progress_preserves_iteration_and_suppresses_output():
    output = StringIO()
    progress = tqdm(range(3), file=output, disable=True, leave=True)
    try:
        assert list(progress) == [0, 1, 2]
        progress.update(5)
    finally:
        progress.close()

    assert progress.n == 0
    assert output.getvalue() == ""
