# test_tqdm_interface.py
"""
Unit tests for the public interface of tqdm, focusing on
- format_sizeof
- format_meter
- tqdm class constructor/update/close behavior

Only stdlib, pytest and tqdm are used.
"""

import io
import re
import sys

import pytest

from tqdm import tqdm
from tqdm import format_sizeof
from tqdm import format_meter
from tqdm import format_interval


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def strip_ansi(s: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", s)


class StringIOWithWrite(io.StringIO):
    """StringIO that also exposes flush (it already does) and records calls."""

    def __init__(self):
        super().__init__()
        self.flush_calls = 0

    def flush(self):
        self.flush_calls += 1
        super().flush()


# ---------------------------------------------------------------------------
# format_sizeof
# ---------------------------------------------------------------------------

class TestFormatSizeof:
    def test_below_1000_returns_two_decimals(self):
        assert format_sizeof(0) == "0.00"
        assert format_sizeof(1) == "1.00"
        assert format_sizeof(5.5) == "5.50"
        assert format_sizeof(9.99) == "9.99"

    def test_below_100_returns_one_decimal(self):
        assert format_sizeof(10) == "10.0"
        assert format_sizeof(12.345) == "12.3"
        assert format_sizeof(99.9) == "99.9"

    def test_below_1000_returns_no_decimal(self):
        assert format_sizeof(100) == "100"
        assert format_sizeof(999) == "999"
        assert format_sizeof(999.99) == "1000"  # rounding

    def test_kilobytes(self):
        assert format_sizeof(1000) == "1.00K"
        assert format_sizeof(1500) == "1.50K"
        assert format_sizeof(12345) == "12.3K"
        assert format_sizeof(999999) == "1000K"

    def test_megabytes(self):
        assert format_sizeof(1_000_000) == "1.00M"
        assert format_sizeof(2_500_000) == "2.50M"

    def test_gigabytes(self):
        assert format_sizeof(1_000_000_000) == "1.00G"

    def test_suffix_appended(self):
        assert format_sizeof(10, "B") == "10.0B"
        assert format_sizeof(1_000_000, "B") == "1.00MB"

    def test_negative_numbers(self):
        # Abs value is used to decide unit width; sign is kept in output
        assert format_sizeof(-5) == "-5.00"
        assert format_sizeof(-1500) == "-1.50K"

    def test_very_large_returns_yottabyte(self):
        # Beyond Z (10^24) - falls through to the Y branch
        result = format_sizeof(10**27)
        assert result.endswith("Y")
        assert result.startswith("1.0")


# ---------------------------------------------------------------------------
# format_meter - basics
# ---------------------------------------------------------------------------

class TestFormatMeterBasics:
    def test_start_state_contains_zero_percent(self):
        out = strip_ansi(format_meter(0, 100, 0))
        assert "0%" in out
        assert "0/100" in out

    def test_finished_state_contains_full_percentage(self):
        out = strip_ansi(format_meter(100, 100, 10))
        assert "100%" in out
        assert "100/100" in out

    def test_halfway_contains_fifty_percent(self):
        out = strip_ansi(format_meter(50, 100, 5))
        assert "50%" in out

    def test_elapsed_formatted_as_interval(self):
        out = strip_ansi(format_meter(50, 100, 65))  # 1:05
        assert "01:05" in out

    def test_rate_without_unit_scale_has_two_decimals(self):
        # 50 items in 5 seconds -> 10.00 it/s
        out = strip_ansi(format_meter(50, 100, 5))
        assert "10.00it/s" in out

    def test_rate_with_unit_scale(self):
        out = strip_ansi(format_meter(50_000, 100_000, 1, unit_scale=True))
        assert "50.0Kit/s" in out

    def test_unit_scale_formats_counters(self):
        out = strip_ansi(format_meter(5_000, 10_000, 1, unit_scale=True))
        assert "5.00K" in out
        assert "10.0K" in out

    def test_prefix_included(self):
        out = strip_ansi(format_meter(10, 100, 1, prefix="Loading: "))
        assert out.startswith("Loading: ")

    def test_ncols_zero_has_no_bar_chars(self):
        out = strip_ansi(format_meter(50, 100, 5, ncols=0))
        # Should be stats only, no block characters, no '#' bar
        assert "50%" in out
        assert "50/100" in out
        assert "\u2588" not in out
        assert "#" not in out

    def test_ascii_uses_hash_blocks(self):
        out = strip_ansi(format_meter(50, 100, 5, ncols=60, ascii=True))
        assert "#" in out
        # Should NOT contain unicode block characters
        assert "\u2588" not in out

    def test_unicode_uses_block_characters(self):
        out = strip_ansi(format_meter(50, 100, 5, ncols=60, ascii=False))
        assert "\u2588" in out
        assert "#" not in out


# ---------------------------------------------------------------------------
# format_meter - edge cases
# ---------------------------------------------------------------------------

class TestFormatMeterEdgeCases:
    def test_total_none_shows_only_stats(self):
        out = strip_ansi(format_meter(10, None, 2))
        assert "10it" in out
        # No percentage, no ETA
        assert "%" not in out
        assert "<" not in out

    def test_total_none_rate_shown(self):
        out = strip_ansi(format_meter(10, None, 2))
        assert "5.00it/s" in out

    def test_zero_elapsed_rate_is_question_mark(self):
        out = strip_ansi(format_meter(0, 100, 0))
        assert "?it/s" in out

    def test_zero_iterations_remaining_is_question_mark(self):
        # n==0, total>0 -> ETA is '?', bar at 0%
        out = strip_ansi(format_meter(0, 100, 0))
        assert "?" in out

    def test_n_greater_than_total_falls_back_to_stats(self):
        # n > total -> total becomes None -> only stats shown
        out = strip_ansi(format_meter(150, 100, 10))
        assert "%" not in out
        assert "150it" in out

    def test_custom_unit(self):
        out = strip_ansi(format_meter(10, 100, 1, unit="B"))
        assert "10it" not in out  # make sure default is not used
        # rate will contain unit "B/s"
        assert "B/s" in out

    def test_remaining_time_increases_with_partial_progress(self):
        # 50/100 in 5 sec -> 5 sec remaining
        out = strip_ansi(format_meter(50, 100, 5))
        assert "<00:05" in out


# ---------------------------------------------------------------------------
# format_interval (supporting function used by format_meter)
# ---------------------------------------------------------------------------

class TestFormatInterval:
    def test_basic_formats(self):
        assert format_interval(0) == "00:00"
        assert format_interval(65) == "01:05"
        assert format_interval(3661) == "1:01:01"

    def test_none_returns_question_mark(self):
        assert format_interval(None) == "?"


# ---------------------------------------------------------------------------
# tqdm class
# ---------------------------------------------------------------------------

class TestTqdmClass:
    def test_total_inferred_from_iterable_length(self):
        fp = StringIOWithWrite()
        t = tqdm(range(10), file=fp, disable=False)
        assert t.total == 10
        t.close()

    def test_explicit_total_overrides_iterable_length(self):
        fp = StringIOWithWrite()
        t = tqdm(range(10), total=5, file=fp, disable=False)
        assert t.total == 5
        t.close()

    def test_total_none_for_unsized_iterable(self):
        def gen():
            yield 1
            yield 2
        fp = StringIOWithWrite()
        t = tqdm(gen(), file=fp, disable=False)
        assert t.total is None
        t.close()

    def test_disable_does_not_write(self):
        fp = StringIOWithWrite()
        t = tqdm(range(5), file=fp, disable=True)
        assert fp.getvalue() == ""
        for _ in t:
            pass
        assert fp.getvalue() == ""

    def test_desc_prefix_in_output(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, desc="Downloading", file=fp, disable=False)
        t.close()
        assert "Downloading" in strip_ansi(fp.getvalue())

    def test_iteration_yields_all_items(self):
        fp = StringIOWithWrite()
        items = list(tqdm(range(5), file=fp, disable=True))
        assert items == [0, 1, 2, 3, 4]

    def test_update_increments_n(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, file=fp, disable=False)
        assert t.n == 0
        t.update()
        assert t.n == 1
        t.update(3)
        assert t.n == 4
        t.close()

    def test_update_with_non_positive_increments_by_one(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, file=fp, disable=False)
        t.update(0)
        assert t.n == 1
        t.update(-5)
        assert t.n == 2
        t.close()

    def test_update_disabled_is_noop(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, file=fp, disable=True)
        t.update(5)
        assert t.n == 0
        t.close()

    def test_len_matches_iterable_length(self):
        fp = StringIOWithWrite()
        t = tqdm(range(7), file=fp, disable=True)
        assert len(t) == 7
        t.close()

    def test_finished_iteration_writes_final_state(self):
        fp = StringIOWithWrite()
        for _ in tqdm(range(10), file=fp, disable=False,
                      mininterval=0, miniters=1):
            pass
        out = strip_ansi(fp.getvalue())
        assert "10/10" in out
        assert "100%" in out

    def test_unit_scale_flag_stored(self):
        fp = StringIOWithWrite()
        t = tqdm(total=1000, unit_scale=True, file=fp, disable=True)
        assert t.unit_scale is True
        t.close()

    def test_default_unit_stored(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, file=fp, disable=True)
        assert t.unit == "it"
        t.close()

    def test_custom_unit_stored(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, unit="B", file=fp, disable=True)
        assert t.unit == "B"
        t.close()

    def test_ascii_flag_stored(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, ascii=True, file=fp, disable=True)
        assert t.ascii is True
        t.close()

    def test_miniters_sets_mininterval_to_zero(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, miniters=5, file=fp, disable=True)
        assert t.miniters == 5
        assert t.mininterval == 0
        assert t.dynamic_miniters is False
        t.close()

    def test_close_is_idempotent(self):
        fp = StringIOWithWrite()
        t = tqdm(total=10, file=fp, disable=False)
        t.close()
        t.close()  # should not raise

    def test_writes_to_file_on_init(self):
        fp = StringIOWithWrite()
        tqdm(total=10, file=fp, disable=False).close()
        assert fp.getvalue() != ""
        assert fp.flush_calls >= 1


# ---------------------------------------------------------------------------
# Behavior tests using tqdm with small iteration loops (no monkeypatch needed)
# ---------------------------------------------------------------------------

class TestTqdmBehavior:
    def test_full_progress_reaches_100_percent(self):
        fp = StringIOWithWrite()
        n = 20
        for _ in tqdm(range(n), total=n, file=fp, disable=False,
                      mininterval=0, miniters=1):
            pass
        out = strip_ansi(fp.getvalue())
        assert f"{n}/{n}" in out
        assert "100%" in out

    def test_partial_progress_shows_rate(self):
        fp = StringIOWithWrite()
        t = tqdm(total=1000, file=fp, disable=False, mininterval=0,
                 miniters=1)
        for _ in range(500):
            t.update(1)
        out = strip_ansi(fp.getvalue())
        assert "500/1000" in out
        assert "50%" in out
        t.close()

    def test_iterable_mode_matches_updates(self):
        fp = StringIOWithWrite()
        n = 5
        results = []
        with tqdm(total=n, file=fp, disable=False,
                  mininterval=0, miniters=1) as t:
            for i in range(n):
                results.append(i)
                t.update()
        assert results == list(range(n))
        out = strip_ansi(fp.getvalue())
        assert f"{n}/{n}" in out
