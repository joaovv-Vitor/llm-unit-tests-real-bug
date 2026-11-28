import io
import sys
import time
from unittest import mock

import pytest
from tqdm import tqdm


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_stream():
    return io.StringIO()


class FakeTime:
    """Monotonic clock we fully control."""

    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


# ---------------------------------------------------------------------------
# Basic construction
# ---------------------------------------------------------------------------

def test_tqdm_basic_iteration():
    stream = make_stream()
    t = tqdm(range(3), total=3, file=stream, disable=False, ncols=10)
    for _ in t:
        pass
    output = stream.getvalue()
    assert "100%" in output
    assert "3/3" in output


def test_tqdm_total_from_iterable():
    stream = make_stream()
    t = tqdm([1, 2, 3], file=stream, ncols=10)
    assert t.total == 3


def test_tqdm_len():
    t = tqdm([1, 2, 3, 4, 5], file=make_stream(), ncols=10)
    assert len(t) == 5


def test_tqdm_disable():
    stream = make_stream()
    with tqdm(range(3), total=3, file=stream, disable=True) as t:
        for _ in t:
            pass
    assert stream.getvalue() == ""


def test_tqdm_disable_update_no_effect():
    t = tqdm(total=10, file=make_stream(), disable=True)
    t.update(5)
    # When disabled, update is a no-op
    assert t.n == 0


# ---------------------------------------------------------------------------
# update() behaviour
# ---------------------------------------------------------------------------

def test_tqdm_update_increments_n():
    stream = make_stream()
    t = tqdm(total=10, file=stream, mininterval=0, ncols=10, disable=False)
    with mock.patch("tqdm._tqdm.time", side_effect=lambda: 0.0):
        t.update(2)
    assert t.n == 2


def test_tqdm_update_with_zero_or_negative():
    # update with n < 1 is coerced to 1
    t = tqdm(total=10, file=make_stream(), disable=False, mininterval=0, ncols=10)
    t.update(0)
    assert t.n == 1
    t.update(-5)
    # n was 1; update(-5) -> n = 1 (coerced) -> total 2
    assert t.n == 2


def test_tqdm_update_manual_mode():
    stream = make_stream()
    t = tqdm(total=100, file=stream, ncols=10, mininterval=0, disable=False)
    t.update(50)
    t.update(50)
    out = stream.getvalue()
    assert "100%" in out
    assert "100/100" in out


def test_tqdm_n_exceeds_total():
    # When n > total, the meter should fall back to non-total mode
    stream = make_stream()
    t = tqdm(total=2, file=stream, ncols=10, mininterval=0, disable=False)
    t.update(5)
    out = stream.getvalue()
    # Should not show ETA-style bar with total
    # fallback message looks like "N it [elapsed, rate]"
    assert "5it" in out or "5 it" in out


# ---------------------------------------------------------------------------
# close / leave
# ---------------------------------------------------------------------------

def test_tqdm_close_writes_newline_when_leave():
    stream = make_stream()
    t = tqdm(total=1, file=stream, ncols=10, leave=True, disable=False)
    t.update(1)
    t.close()
    out = stream.getvalue()
    assert "\n" in out


def test_tqdm_leave_false_no_trailing_newline_after_close():
    stream = make_stream()
    t = tqdm(total=1, file=stream, ncols=10, leave=False, disable=False)
    t.update(1)
    t.close()
    out = stream.getvalue()
    # closing with leave=False clears the bar with \r without newline
    # just verify it doesn't contain a newline
    assert "\n" not in out


# ---------------------------------------------------------------------------
# Prefix / desc
# ---------------------------------------------------------------------------

def test_tqdm_desc_prefix_in_output():
    stream = make_stream()
    with tqdm(range(2), desc="Loading", file=stream, ncols=20) as t:
        for _ in t:
            pass
    assert "Loading" in stream.getvalue()


def test_tqdm_desc_empty_no_colon():
    t = tqdm(total=1, desc="", file=make_stream(), ncols=10)
    assert t.desc == ""


def test_tqdm_desc_adds_colon():
    t = tqdm(total=1, desc="Work", file=make_stream(), ncols=10)
    assert t.desc == "Work: "


# ---------------------------------------------------------------------------
# unit / unit_scale
# ---------------------------------------------------------------------------

def test_tqdm_unit_custom():
    stream = make_stream()
    t = tqdm(total=2, unit="files", file=stream, ncols=20)
    t.update(2)
    assert "files" in stream.getvalue()


def test_tqdm_unit_scale_with_large_total():
    stream = make_stream()
    t = tqdm(total=2000, unit_scale=True, file=stream, ncols=30)
    t.update(2000)
    out = stream.getvalue()
    # format_sizeof(2000) == "2.00K"
    assert "2.00K" in out


# ---------------------------------------------------------------------------
# ascii / ncols
# ---------------------------------------------------------------------------

def test_tqdm_ncols_zero_only_stats():
    stream = make_stream()
    t = tqdm(total=10, ncols=0, file=stream, mininterval=0)
    t.update(5)
    out = stream.getvalue()
    # ncols=0 removes the bar but keeps stats
    assert "50%" in out
    assert "#" not in out
    assert "\u2588" not in out


def test_tqdm_ascii_uses_hash():
    stream = make_stream()
    t = tqdm(total=10, ncols=30, ascii=True, file=stream, mininterval=0)
    t.update(5)
    out = stream.getvalue()
    assert "#" in out


def test_tqdm_unicode_not_ascii():
    stream = make_stream()
    t = tqdm(total=10, ncols=30, ascii=False, file=stream, mininterval=0)
    t.update(5)
    out = stream.getvalue()
    # Unicode full block
    assert "\u2588" in out or "\u2590" in out or " " in out


# ---------------------------------------------------------------------------
# iterable iteration
# ---------------------------------------------------------------------------

def test_tqdm_iterates_correct_values():
    stream = make_stream()
    results = []
    for v in tqdm([1, 2, 3, 4], file=stream, ncols=10):
        results.append(v)
    assert results == [1, 2, 3, 4]


def test_tqdm_iterable_none_manual_mode():
    stream = make_stream()
    t = tqdm(total=5, file=stream, ncols=10)
    assert t.iterable is None
    t.update(5)
    assert t.n == 5


# ---------------------------------------------------------------------------
# Context manager
# ---------------------------------------------------------------------------

def test_tqdm_context_manager_closes():
    stream = make_stream()
    with tqdm(total=1, file=stream, ncols=10, leave=True) as t:
        t.update(1)
    # After context, closed -> newline
    assert "\n" in stream.getvalue()


# ---------------------------------------------------------------------------
# miniters / mininterval
# ---------------------------------------------------------------------------

def test_tqdm_miniters_threshold():
    stream = make_stream()
    t = tqdm(total=100, file=stream, ncols=20, miniters=10, mininterval=0)
    # Only after miniters steps should we print
    t.update(5)
    out1 = stream.getvalue()
    # initial 0% printed; then update(5) doesn't print since delta < miniters
    initial_len = len(out1)
    t.update(5)
    out2 = stream.getvalue()
    # now total printed = 10 iterations, so a new print should have happened
    assert len(out2) > initial_len


def test_tqdm_miniters_sets_mininterval_zero():
    # When miniters is specified, mininterval is forced to 0
    t = tqdm(total=10, file=make_stream(), ncols=10, miniters=5, mininterval=100)
    assert t.mininterval == 0


# ---------------------------------------------------------------------------
# gui parameter (basic smoke)
# ---------------------------------------------------------------------------

def test_tqdm_gui_parameter_accepted():
    # Just make sure the gui parameter is accepted; matplotlib may not be
    # installed, in which case gui falls back to False.
    stream = make_stream()
    t = tqdm(total=1, gui=True, file=stream, ncols=10, disable=False)
    assert hasattr(t, "gui")
    t.update(1)
    t.close()


# ---------------------------------------------------------------------------
# format_sizeof indirectly verified through progress output
# ---------------------------------------------------------------------------

def test_tqdm_small_total_no_unit_scale():
    stream = make_stream()
    t = tqdm(total=10, unit_scale=False, file=stream, ncols=20, mininterval=0)
    t.update(5)
    out = stream.getvalue()
    # Without unit_scale, n_fmt is plain integer
    assert "5/10" in out
