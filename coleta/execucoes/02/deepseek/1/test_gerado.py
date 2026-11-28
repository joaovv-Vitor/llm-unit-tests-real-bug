"""Test suite for tqdm.format_meter and tqdm.utils.disp_trim."""

import re
import pytest
from tqdm import tqdm
from tqdm.utils import disp_trim, disp_len


ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def strip_ansi(s):
    return ANSI_RE.sub("", s)


# ---------------------------------------------------------------------------
# Basic formatting
# ---------------------------------------------------------------------------
class TestFormatMeterBasics:
    def test_returns_string(self):
        out = tqdm.format_meter(0, 10, 1.0)
        assert isinstance(out, str)

    def test_simple_progress_contains_fractions(self):
        out = tqdm.format_meter(5, 10, 1.0)
        assert "5/10" in out
        assert "50%" in out

    def test_zero_progress(self):
        out = tqdm.format_meter(0, 10, 1.0)
        assert "0/10" in out
        assert "0%" in out

    def test_full_progress(self):
        out = tqdm.format_meter(10, 10, 1.0)
        assert "10/10" in out
        assert "100%" in out

    def test_no_total_shows_question_mark(self):
        out = tqdm.format_meter(5, None, 1.0)
        assert "5/?" in out

    def test_no_total_has_no_percentage(self):
        out = tqdm.format_meter(5, None, 1.0)
        assert "%" not in out

    def test_total_none_with_bar_format(self):
        out = tqdm.format_meter(5, None, 1.0, bar_format="{l_bar}{bar}{r_bar}")
        assert "5/?" in out

    def test_prefix_appears(self):
        out = tqdm.format_meter(5, 10, 1.0, prefix="Loading")
        assert "Loading" in out
        assert "Loading:" in out

    def test_prefix_with_colon_not_duplicated(self):
        out = tqdm.format_meter(5, 10, 1.0, prefix="Loading: ")
        # shouldn't produce "Loading: : "
        assert "Loading: :" not in out
        assert "Loading:" in out

    def test_n_ge_total_resets_total(self):
        # n exceeds total -> total ignored (float tolerance)
        out = tqdm.format_meter(11, 10, 1.0)
        assert "11/?" in out
        assert "%" not in out

    def test_float_imprecision_allowed(self):
        # 10.2 < 10 + 0.5 -> total kept
        out = tqdm.format_meter(10.2, 10, 1.0)
        assert "10" in out
        # % should still be present (total retained)
        assert "%" in out


# ---------------------------------------------------------------------------
# Elapsed / remaining / rate
# ---------------------------------------------------------------------------
class TestFormatMeterTiming:
    def test_elapsed_appears(self):
        out = tqdm.format_meter(5, 10, 3.0)
        assert "00:03" in out

    def test_remaining_appears(self):
        # 5/10 done in 3s -> rate 5/3 -> remaining = 3s
        out = tqdm.format_meter(5, 10, 3.0)
        assert "00:03<00:03" in out

    def test_remaining_unknown_without_elapsed(self):
        out = tqdm.format_meter(0, 10, 0)
        assert "?" in out

    def test_rate_manual_override(self):
        out = tqdm.format_meter(10, 20, 100.0, rate=5.0)
        # rate=5.0 -> "5.00it/s"
        assert "5.00it/s" in out

    def test_rate_computed_from_n_elapsed(self):
        # 10 it in 2s -> 5 it/s
        out = tqdm.format_meter(10, 20, 2.0)
        assert "5.00it/s" in out

    def test_rate_inverse_when_less_than_one(self):
        # n=1, elapsed=10 -> rate=0.1, inverse=10 -> "10.00s/it"
        out = tqdm.format_meter(1, 10, 10.0)
        assert "s/it" in out

    def test_custom_unit_in_rate(self):
        out = tqdm.format_meter(10, 20, 1.0, unit="B")
        assert "10.00B/s" in out

    def test_custom_unit_divisor(self):
        out = tqdm.format_meter(10, 20, 1.0, unit="B", unit_scale=True, unit_divisor=1024)
        # 10 B in 1s -> "10.00B/s"? format_sizeof uses divisor 1024 with default n=<1000
        assert "B/s" in out


# ---------------------------------------------------------------------------
# ncols behavior
# ---------------------------------------------------------------------------
class TestFormatMeterNcols:
    def test_ncols_zero_no_bar(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=0)
        # no bar characters, only stats
        assert "|" in out
        # bar char '#' shouldn't be present
        assert "#" not in out

    def test_ncols_limits_width(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=30)
        assert disp_len(out) <= 30

    def test_ncols_small_still_returns(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=20)
        assert isinstance(out, str)
        assert disp_len(out) <= 20


# ---------------------------------------------------------------------------
# ascii / unicode
# ---------------------------------------------------------------------------
class TestFormatMeterAscii:
    def test_default_uses_unicode_bar(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=20)
        # unicode block characters
        assert any(ch in out for ch in "█▉▊▋▌▍▎▏")

    def test_ascii_true_uses_ascii(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=20, ascii=True)
        # ASCII charset: " 123456789#"
        assert not any(ch in out for ch in "█▉▊▋▌▍▎▏")
        assert "#" in out or any(c in out for c in "123456789")

    def test_ascii_custom_charset(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=20, ascii=" .oO")
        assert isinstance(out, str)


# ---------------------------------------------------------------------------
# unit_scale
# ---------------------------------------------------------------------------
class TestFormatMeterUnitScale:
    def test_unit_scale_true_formats_large_numbers(self):
        out = tqdm.format_meter(1500, 3000, 1.0, unit_scale=True)
        assert "k" in out.lower()

    def test_unit_scale_custom_numeric(self):
        # custom scale multiplies n by value
        out = tqdm.format_meter(1, 10, 1.0, unit_scale=1000)
        # n becomes 1000
        assert "1000" in out

    def test_unit_scale_false_plain_numbers(self):
        out = tqdm.format_meter(1500, 3000, 1.0)
        assert "1500/3000" in out

    def test_unit_scale_custom_divisor(self):
        out = tqdm.format_meter(1500, 3000, 1.0, unit_scale=True, unit_divisor=1024)
        assert isinstance(out, str)


# ---------------------------------------------------------------------------
# postfix
# ---------------------------------------------------------------------------
class TestFormatMeterPostfix:
    def test_postfix_string_added(self):
        out = tqdm.format_meter(5, 10, 1.0, postfix="loss=0.1")
        assert "loss=0.1" in out
        assert ", loss=0.1" in out

    def test_postfix_dict_does_not_crash(self):
        out = tqdm.format_meter(5, 10, 1.0, postfix={"loss": 0.1})
        assert isinstance(out, str)

    def test_postfix_none_no_extra(self):
        out = tqdm.format_meter(5, 10, 1.0, postfix=None)
        assert isinstance(out, str)


# ---------------------------------------------------------------------------
# bar_format
# ---------------------------------------------------------------------------
class TestFormatMeterBarFormat:
    def test_custom_bar_format(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="{n}/{total}")
        assert out == "5/10"

    def test_bar_format_uses_bar(self):
        out = tqdm.format_meter(5, 10, 1.0, ncols=20, bar_format="{bar}")
        assert isinstance(out, str)
        assert disp_len(out) > 0

    def test_bar_format_desc_colon_removed_when_no_prefix(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="{desc}: {n}")
        assert out.strip().startswith("5")

    def test_bar_format_no_bar_returns_as_is(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="n={n} total={total}")
        assert out == "n=5 total=10"

    def test_bar_format_percentage_var(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="{percentage}")
        assert out == "50.0"

    def test_bar_format_elapsed(self):
        out = tqdm.format_meter(5, 10, 3.0, bar_format="{elapsed}")
        assert out == "00:03"

    def test_bar_format_remaining(self):
        out = tqdm.format_meter(5, 10, 3.0, bar_format="{remaining}")
        assert out == "00:03"

    def test_bar_format_l_bar(self):
        out = tqdm.format_meter(5, 10, 1.0, prefix="P", bar_format="{l_bar}")
        assert "P" in out
        assert "50%" in out

    def test_bar_format_r_bar(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="{r_bar}")
        assert "5/10" in out


# ---------------------------------------------------------------------------
# format_meter extras
# ---------------------------------------------------------------------------
class TestFormatMeterExtras:
    def test_extra_kwargs_accepted(self):
        out = tqdm.format_meter(5, 10, 1.0, bar_format="{custom}", custom="x")
        assert out == "x"

    def test_returns_str_always(self):
        for kwargs in ({}, {"ncols": 0}, {"ncols": 20},
                       {"bar_format": "{n}"}, {"total": None}):
            n = kwargs.pop("n", 5)
            total = kwargs.pop("total", 10) if "total" not in kwargs else None
            # ensure total kw handled
        # simple sanity:
        assert isinstance(tqdm.format_meter(5, 10, 1.0), str)
        assert isinstance(tqdm.format_meter(5, None, 1.0), str)


# ---------------------------------------------------------------------------
# disp_trim / disp_len
# ---------------------------------------------------------------------------
class TestDispTrim:
    def test_short_string_unchanged(self):
        assert disp_trim("hello", 10) == "hello"

    def test_trims_to_length(self):
        assert disp_trim("abcdefghij", 5) == "abcde"

    def test_trims_ansi_string(self):
        s = "\033[31mabcdef\033[0m"
        out = disp_trim(s, 3)
        # removes chars (with ANSI codes remaining and possible reset)
        assert disp_len(out) <= 3 or out.endswith("\033[0m")
        assert strip_ansi(out)[:3] == "abc"

    def test_no_ansi_trim_returns_prefix(self):
        assert disp_trim("abcdefghij", 5) == "abcde"

    def test_disp_len_counts_visible(self):
        assert disp_len("abc") == 3

    def test_disp_len_ignores_ansi(self):
        assert disp_len("\033[31mabc\033[0m") == 3

    def test_trim_exact_length(self):
        assert disp_trim("abcde", 5) == "abcde"

    def test_trim_zero_length(self):
        out = disp_trim("hello", 0)
        assert strip_ansi(out) == "" or out == ""


# ---------------------------------------------------------------------------
# format_interval (used internally)
# ---------------------------------------------------------------------------
class TestFormatInterval:
    def test_zero(self):
        assert tqdm.format_interval(0) == "00:00"

    def test_seconds(self):
        assert tqdm.format_interval(5) == "00:05"

    def test_minutes(self):
        assert tqdm.format_interval(65) == "01:05"

    def test_hours(self):
        assert tqdm.format_interval(3665) == "01:01:05"

    def test_large_hours(self):
        out = tqdm.format_interval(360000)
        assert ":" in out
