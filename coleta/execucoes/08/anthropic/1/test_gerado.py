# test_format_meter.py
import pytest

from tqdm import tqdm

FULL = "\u2588"


def fm(*args, **kwargs):
    return tqdm.format_meter(*args, **kwargs)


# ---------------------------------------------------------------- with total
def test_zero_progress_no_elapsed_unicode():
    out = fm(0, 100, 0)
    assert out == "  0%|" + " " * 10 + "| 0/100 [00:00<?, ?it/s]"


def test_half_progress_ascii_exact():
    out = fm(50, 100, 10, ascii=True)
    assert out == " 50%|#####     | 50/100 [00:10<00:10,  5.00it/s]"


def test_half_progress_unicode_exact():
    out = fm(50, 100, 10)
    assert out == " 50%|" + FULL * 5 + " " * 5 + "| 50/100 [00:10<00:10,  5.00it/s]"


def test_complete_ascii_exact():
    out = fm(100, 100, 10, ascii=True)
    assert out == "100%|##########| 100/100 [00:10<00:00, 10.00it/s]"


def test_complete_unicode_bar_is_full():
    out = fm(100, 100, 10)
    assert out.startswith("100%|" + FULL * 10 + "|")


def test_fractional_bar_ascii():
    # 25% of 10 chars = 2.5 -> two full chars + fractional digit '5'
    out = fm(25, 100, 5, ascii=True)
    assert " 25%|##5       | 25/100 " in out


def test_fractional_bar_unicode():
    # 2.5 chars -> two full blocks + half block (U+258C)
    out = fm(25, 100, 5)
    assert " 25%|" + FULL * 2 + "\u258c" + " " * 7 + "|" in out


def test_percentage_text():
    assert fm(1, 4, 1, ascii=True).startswith(" 25%|")
    assert fm(3, 4, 1, ascii=True).startswith(" 75%|")


def test_remaining_time_estimated_from_rate():
    out = fm(25, 100, 25, ascii=True)  # rate 1/s, 75 left
    assert "[00:25<01:15," in out


def test_hours_in_interval():
    out = fm(1, 10, 3661, ascii=True)
    assert "[1:01:01<" in out


def test_manual_rate_overrides_average():
    out = fm(10, 100, 100, rate=2, ascii=True)
    # remaining = 90 / 2 = 45s
    assert "[01:40<00:45,  2.00it/s]" in out


def test_slow_rate_shows_seconds_per_item():
    out = fm(1, 10, 4, ascii=True)  # 0.25 it/s -> 4 s/it
    assert out.endswith(" 4.00s/it]")


def test_custom_unit():
    out = fm(50, 100, 10, unit="B", ascii=True)
    assert out.endswith("5.00B/s]")


def test_prefix_included_at_start():
    out = fm(50, 100, 10, prefix="Test: ", ascii=True)
    assert out.startswith("Test:  50%|")


# ---------------------------------------------------------------------- ncols
@pytest.mark.parametrize("ncols", [50, 60, 80, 120])
def test_ncols_total_width_ascii(ncols):
    assert len(fm(50, 100, 10, ncols=ncols, ascii=True)) == ncols


@pytest.mark.parametrize("ncols", [60, 80])
def test_ncols_total_width_unicode(ncols):
    assert len(fm(50, 100, 10, ncols=ncols)) == ncols


def test_ncols_with_prefix_counts_prefix():
    out = fm(50, 100, 10, ncols=70, prefix="abc: ", ascii=True)
    assert len(out) == 70
    assert out.startswith("abc: ")


def test_ncols_zero_prints_stats_only():
    out = fm(50, 100, 10, ncols=0)
    assert out == " 50% 50/100 [00:10<00:10,  5.00it/s]"
    assert "|" not in out
    assert "#" not in out and FULL not in out


def test_ncols_too_small_still_has_minimal_bar():
    out = fm(50, 100, 10, ncols=5, ascii=True)
    assert " 50%|" in out
    assert "| 50/100 [" in out


# ---------------------------------------------------------------- no total
def test_total_none():
    out = fm(10, None, 5)
    assert out == "10it [00:05,  2.00it/s]"


def test_total_zero_treated_as_unknown():
    assert fm(10, 0, 5) == "10it [00:05,  2.00it/s]"


def test_total_none_with_prefix_and_unit():
    out = fm(10, None, 5, prefix="dl: ", unit="B")
    assert out == "dl: 10B [00:05,  2.00B/s]"


def test_total_none_zero_elapsed_unknown_rate():
    assert fm(0, None, 0) == "0it [00:00, ?it/s]"


def test_total_none_has_no_bar_or_percent():
    out = fm(10, None, 5)
    assert "%" not in out and "|" not in out


def test_n_greater_than_total_drops_total():
    out = fm(150, 100, 10)
    assert out == "150it [00:10, 15.00it/s]"


def test_n_equal_total_keeps_total():
    assert "100/100" in fm(100, 100, 10)


# ---------------------------------------------------------------- unit_scale
def test_unit_scale_uses_si_suffix():
    out = fm(10000, 100000, 10, unit_scale=True, ascii=True)
    assert "K" in out
    assert "10000" not in out
    assert "100000" not in out


def test_unit_scale_no_total():
    out = fm(5000, None, 10, unit_scale=True)
    assert "K" in out
    assert "5000" not in out
    assert out.startswith("5.00Kit [00:10,")


def test_unit_scale_small_numbers_unchanged_scale():
    out = fm(5, 10, 1, unit_scale=True, ascii=True)
    assert "K" not in out and "M" not in out


# ---------------------------------------------------------------- bar_format
def test_bar_format_without_bar_placeholder():
    out = fm(50, 100, 10, bar_format="{n_fmt}/{total_fmt} {percentage:.0f}%")
    assert out == "50/100 50%"


def test_bar_format_stats_fields():
    out = fm(50, 100, 10, bar_format="{elapsed}|{remaining}|{rate_fmt}")
    assert out == "00:10|00:10| 5.00it/s"


def test_bar_format_desc_and_n():
    out = fm(5, 10, 1, prefix="abc", bar_format="{desc}:{n}/{total}")
    assert out == "abc:5/10"


def test_bar_format_ignored_when_no_total():
    out = fm(10, None, 5, bar_format="{n}")
    assert out == "10it [00:05,  2.00it/s]"
