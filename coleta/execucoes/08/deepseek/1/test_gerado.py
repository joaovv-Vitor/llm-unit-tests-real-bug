"""Unit tests for tqdm.format_meter public interface."""

import pytest
from tqdm import tqdm


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fmt(**kwargs):
    """Call format_meter with sensible defaults, overridable via kwargs."""
    defaults = dict(
        n=0,
        total=None,
        elapsed=0,
        ncols=None,
        prefix="",
        ascii=False,
        unit="it",
        unit_scale=False,
        rate=None,
        bar_format=None,
    )
    defaults.update(kwargs)
    return tqdm.format_meter(**defaults)


# ---------------------------------------------------------------------------
# No total: only basic statistics
# ---------------------------------------------------------------------------

class TestNoTotal:
    def test_returns_string(self):
        out = fmt(n=5, total=None, elapsed=10)
        assert isinstance(out, str)
        assert out != ""

    def test_contains_progress_count_and_unit(self):
        out = fmt(n=5, total=None, elapsed=10)
        assert "5it" in out

    def test_custom_unit_used(self):
        out = fmt(n=3, total=None, elapsed=2, unit="steps")
        assert "3steps" in out

    def test_custom_prefix_included(self):
        out = fmt(n=1, total=None, elapsed=1, prefix="Loading: ")
        assert out.startswith("Loading: ")

    def test_no_eta_placeholder(self):
        # Without total there is no ETA template "expected<remaining"
        out = fmt(n=1, total=None, elapsed=1)
        assert "<" not in out

    def test_rate_displayed_when_elapsed_positive(self):
        # n/elapsed = 5, rate_fmt should be " 5.00it/s"
        out = fmt(n=5, total=None, elapsed=1)
        assert "5.00it/s" in out

    def test_rate_question_mark_when_no_elapsed_and_no_rate(self):
        out = fmt(n=5, total=None, elapsed=0)
        assert "?" in out


# ---------------------------------------------------------------------------
# Sanity: n > total resets total to None
# ---------------------------------------------------------------------------

class TestSanityTotalReset:
    def test_n_greater_than_total_behaves_as_no_total(self):
        out = fmt(n=10, total=5, elapsed=2)
        # Behave like "no total": only stats, no percentage
        assert "%" not in out
        assert "10it" in out

    def test_total_zero_treated_as_unknown(self):
        out = fmt(n=0, total=0, elapsed=1)
        assert "%" not in out


# ---------------------------------------------------------------------------
# With total: percentage, bar, rate, ETA
# ---------------------------------------------------------------------------

class TestWithTotal:
    def test_percentage_reflected(self):
        # 50 of 100 -> ' 50%'
        out = fmt(n=50, total=100, elapsed=10)
        assert " 50%" in out

    def test_full_percentage(self):
        out = fmt(n=100, total=100, elapsed=10)
        assert "100%" in out

    def test_fraction_counts_in_r_bar(self):
        out = fmt(n=25, total=100, elapsed=5, ncols=60)
        assert "25/100" in out

    def test_eta_present_with_known_rate(self):
        out = fmt(n=50, total=100, elapsed=10, ncols=80)
        # r_bar format: | n/total [elapsed<remaining, rate]
        assert "<" in out
        assert "?" not in out.split("<", 1)[1].split(",", 1)[0]

    def test_eta_unknown_without_rate(self):
        # elapsed=0 and rate=None -> rate None -> remaining '?'
        out = fmt(n=50, total=100, elapsed=0, ncols=80)
        # ETA shows '?'
        left, right = out.split("[", 1)
        eta = right.split("<", 1)[1].split(",", 1)[0]
        assert eta == "?"

    def test_manual_rate_override(self):
        # Even with elapsed huge, explicit rate should be used
        out = fmt(n=50, total=100, elapsed=1000, rate=10, ncols=80)
        assert "<" in out
        # remaining = (100-50)/10 = 5s
        assert "00:05" in out

    def test_ncols_zero_returns_only_stats(self):
        out = fmt(n=50, total=100, elapsed=10, ncols=0)
        # No bar should be rendered; starts with percentage
        assert out.startswith(" 50%")
        assert "|" in out
        # No unicode block chars
        assert "\u2588" not in out

    def test_bar_display_ncols_zero_has_no_spaces_for_bar(self):
        out = fmt(n=50, total=100, elapsed=10, ncols=0)
        # format is 'l_bar[:-1] + r_bar[1:]' => one pipe between
        assert out.count("|") == 2


# ---------------------------------------------------------------------------
# Bar rendering (ascii vs unicode)
# ---------------------------------------------------------------------------

class TestBarRendering:
    def test_ascii_bar_uses_hash(self):
        out = fmt(n=50, total=100, elapsed=10, ascii=True, ncols=60)
        assert "#" in out

    def test_unicode_bar_uses_block(self):
        out = fmt(n=50, total=100, elapsed=10, ascii=False, ncols=60)
        assert "\u2588" in out

    def test_zero_progress_bar_is_all_whitespace(self):
        out = fmt(n=0, total=100, elapsed=1, ascii=True, ncols=60)
        assert "#" not in out

    def test_full_bar_no_fraction_left(self):
        out = fmt(n=100, total=100, elapsed=10, ascii=True, ncols=60)
        assert "#" in out
        # Fractional char digits (1-9) should not appear in bar section
        l_end = out.find("|") + 1
        r_start = out.rfind("|")
        bar_section = out[l_end:r_start]
        assert all(c == "#" or c == " " for c in bar_section)

    def test_bar_width_respected_with_ncols(self):
        # With prefix/percentage/r_bar the bar itself is short but bounded
        ncols = 50
        out = fmt(n=50, total=100, elapsed=10, ascii=True, ncols=ncols)
        assert len(out) <= ncols

    def test_default_bar_width_without_ncols(self):
        # Without ncols, bar defaults to width 10
        out = fmt(n=50, total=100, elapsed=10, ascii=True)
        l_end = out.find("|") + 1
        r_start = out.rfind("|")
        bar_section = out[l_end:r_start]
        assert len(bar_section) == 10


# ---------------------------------------------------------------------------
# Custom bar_format
# ---------------------------------------------------------------------------

class TestBarFormat:
    def test_simple_custom_format(self):
        out = fmt(n=30, total=100, elapsed=3,
                  bar_format="{n_fmt}/{total_fmt} {percentage:.0f}%")
        assert out == "30/100 30%"

    def test_bar_placeholder_supported(self):
        out = fmt(n=50, total=100, elapsed=10,
                  bar_format="{l_bar}{bar}{r_bar}", ncols=50)
        assert " 50%" in out
        assert "50/100" in out

    def test_nested_format_with_desc(self):
        out = fmt(n=10, total=100, elapsed=1, prefix="Prog",
                  bar_format="{desc}|{percentage:.0f}%")
        assert out == "Prog|10"

    def test_rate_noinv_available_in_format(self):
        # rate=10 -> rate_noinv_fmt '10.00it/s'
        out = fmt(n=50, total=100, elapsed=5, rate=10,
                  bar_format="{rate_noinv_fmt}")
        assert out == "10.00it/s"

    def test_remaining_placeholder(self):
        out = fmt(n=50, total=100, elapsed=10, rate=10,
                  bar_format="{remaining}")
        assert out == "00:05"

    def test_no_bar_no_truncation(self):
        out = fmt(n=50, total=100, elapsed=10,
                  bar_format="only stats")
        assert out == "only stats"


# ---------------------------------------------------------------------------
# Unit scale
# ---------------------------------------------------------------------------

class TestUnitScale:
    def test_unit_scale_formats_large_numbers(self):
        out = fmt(n=1_500, total=2_000, elapsed=10, unit_scale=True,
                  ascii=True, ncols=80)
        # 1.50k / 2.00k style
        assert "k" in out

    def test_unit_scale_small_numbers_still_displayed(self):
        out = fmt(n=5, total=10, elapsed=1, unit_scale=True,
                  ascii=True, ncols=80)
        assert "5" in out
        assert "10" in out

    def test_no_unit_scale_plain(int_placeholder=None):
        out = fmt(n=1_500, total=2_000, elapsed=10, unit_scale=False,
                  ascii=True, ncols=80)
        assert "1500" in out
        assert "2000" in out


# ---------------------------------------------------------------------------
# Rate formatting logic
# ---------------------------------------------------------------------------

class TestRateFormatting:
    def test_slow_rate_inverted_to_seconds_per_unit(self):
        # n=1 elapsed=1 -> rate=1 it/s -> inv_rate = 1 (since rate<1? no, equals 1)
        # use n=1, elapsed=10 -> rate=0.1 <1 -> inv_rate=10 -> '10.00s/it'
        out = fmt(n=1, total=10, elapsed=10, ascii=True, ncols=80)
        assert "s/it" in out

    def test_normal_rate_units_per_second(self):
        # n=10, elapsed=1 -> rate=10it/s
        out = fmt(n=10, total=100, elapsed=1, ascii=True, ncols=80)
        assert "it/s" in out

    def test_unknown_rate_shows_question(self):
        out = fmt(n=10, total=100, elapsed=0, ascii=True, ncols=80)
        assert "?" in out


# ---------------------------------------------------------------------------
# Interface contract
# ---------------------------------------------------------------------------

class TestInterfaceContract:
    def test_is_static_method(self):
        # Should be callable both on class and instance
        assert callable(tqdm.format_meter)
        # tqdm is a class; ensure calling via class works
        out = tqdm.format_meter(0, None, 0)
        assert isinstance(out, str)

    def test_returns_str_always(self):
        assert isinstance(fmt(n=1, total=2, elapsed=1), str)
        assert isinstance(fmt(n=1, total=None, elapsed=1), str)

    def test_default_constructor_importable(self):
        import tqdm as tqdm_module
        assert hasattr(tqdm_module, "tqdm")
