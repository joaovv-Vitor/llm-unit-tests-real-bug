import pytest
from tqdm import tqdm


def _format(**kwargs):
    defaults = dict(n=0, total=None, elapsed=0)
    defaults.update(kwargs)
    return tqdm.format_meter(**defaults)


# ---------- Basic structure / no total ----------

class TestNoTotal:
    def test_no_total_basic(self):
        out = tqdm.format_meter(n=10, total=None, elapsed=5)
        assert '10it' in out
        assert '[' in out and ']' in out

    def test_no_total_includes_rate(self):
        out = tqdm.format_meter(n=10, total=None, elapsed=2)
        # rate = 5.00
        assert '5.00it/s' in out

    def test_no_total_prefix(self):
        out = tqdm.format_meter(n=10, total=None, elapsed=5, prefix='Hello: ')
        assert out.startswith('Hello: ')

    def test_no_total_unknown_rate(self):
        # elapsed=0 -> no rate
        out = tqdm.format_meter(n=10, total=None, elapsed=0)
        assert '?' in out

    def test_no_total_unit(self):
        out = tqdm.format_meter(n=10, total=None, elapsed=2, unit='epoch')
        assert '10epoch' in out
        assert 'epoch/s' in out


# ---------- Total provided ----------

class TestWithTotal:
    def test_basic_total(self):
        out = tqdm.format_meter(n=0, total=100, elapsed=1)
        assert '0%' in out
        assert '| 0/100 ' in out

    def test_percentage(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=1)
        assert ' 50%' in out or '50%' in out

    def test_percentage_full(self):
        out = tqdm.format_meter(n=100, total=100, elapsed=1)
        assert '100%' in out

    def test_total_less_than_n_becomes_none(self):
        # total < n -> total is None, so no percentage
        out = tqdm.format_meter(n=200, total=100, elapsed=1)
        assert '%' not in out
        assert '200it' in out

    def test_default_bar_present(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=10)
        # default bar length is 10
        # find the bar section between '|' delimiters
        # l_bar ends with '|', r_bar starts with '|'
        first = out.index('|')
        second = out.index('|', first + 1)
        bar_section = out[first + 1:second]
        assert len(bar_section) == 10

    def test_ascii_bar(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=10, ascii=True, ncols=60)
        # ASCII uses 1-9 and '#', not unicode blocks
        assert '\u2588' not in out
        # Should contain '#'
        assert '#' in out

    def test_unicode_bar(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=10, ascii=False, ncols=60)
        # Unicode full block should appear
        assert '\u2588' in out


# ---------- bar_format ----------

class TestBarFormat:
    def test_custom_bar_format_no_bar_key(self):
        out = tqdm.format_meter(
            n=50, total=100, elapsed=5, bar_format='{n_fmt}/{total_fmt}'
        )
        assert out == '50/100'

    def test_custom_bar_format_percentage(self):
        out = tqdm.format_meter(
            n=25, total=100, elapsed=5, bar_format='{percentage:.0f}%'
        )
        assert out == '25%'

    def test_custom_bar_format_with_bar_key(self):
        out = tqdm.format_meter(
            n=50, total=100, elapsed=5, bar_format='{l_bar}{bar}{r_bar}'
        )
        # This is essentially the default
        assert '50%' in out
        assert '| 50/100' in out

    def test_custom_bar_format_desc(self):
        out = tqdm.format_meter(
            n=10, total=100, elapsed=1, prefix='X', bar_format='{desc}{n}'
        )
        assert out == 'X10'

    def test_custom_bar_format_rate_noinv(self):
        out = tqdm.format_meter(
            n=20, total=100, elapsed=4, bar_format='{rate_noinv:.2f}'
        )
        assert out == '5.00'


# ---------- ncols ----------

class TestNcols:
    def test_ncols_zero(self):
        # ncols=0 -> no meter, only l_bar[:-1] + r_bar[1:]
        out = tqdm.format_meter(n=50, total=100, elapsed=5, ncols=0)
        # Should not contain the bar filler characters
        assert '\u2588' not in out
        # Should contain stats
        assert '50/100' in out

    def test_ncols_limits_width(self):
        ncols = 40
        out = tqdm.format_meter(n=50, total=100, elapsed=5, ncols=ncols)
        # tqdm aims for width <= ncols; exact length should be <= ncols
        # Note: unicode width == 1 per char here
        assert len(out) <= ncols

    def test_ncols_default_bar_length_10(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=5, ncols=None)
        first = out.index('|')
        second = out.index('|', first + 1)
        assert len(out[first + 1:second]) == 10


# ---------- rate / elapsed ----------

class TestRateAndElapsed:
    def test_rate_derived_from_n_over_elapsed(self):
        out = tqdm.format_meter(n=10, total=100, elapsed=2)
        assert '5.00it/s' in out

    def test_rate_override(self):
        out = tqdm.format_meter(n=10, total=100, elapsed=2, rate=1)
        # remaining = 90 / 1 = 90s = 0:01:30
        assert '1.00it/s' in out
        assert '0:01:30' in out

    def test_rate_zero_elapsed_unknown(self):
        out = tqdm.format_meter(n=10, total=100, elapsed=0)
        assert '?' in out  # unknown rate

    def test_slow_rate_uses_seconds_per_unit(self):
        # rate < 1 -> show seconds/unit
        out = tqdm.format_meter(n=1, total=100, elapsed=10, unit='it')
        # rate = 0.1 it/s -> 10.00s/it
        assert 's/it' in out

    def test_elapsed_format_in_output(self):
        # 3661 seconds = 1:01:01
        out = tqdm.format_meter(n=50, total=100, elapsed=3661)
        assert '1:01:01' in out


# ---------- unit_scale ----------

class TestUnitScale:
    def test_unit_scale_n(self):
        out = tqdm.format_meter(n=1500, total=10000, elapsed=10, unit_scale=True)
        # 1500 -> 1.50K
        assert '1.50K' in out
        assert '10.00K' in out

    def test_unit_scale_rate(self):
        out = tqdm.format_meter(n=1000, total=5000, elapsed=2, unit_scale=True)
        # rate = 500 it/s
        assert '500' in out

    def test_unit_scale_disabled(self):
        out = tqdm.format_meter(n=1500, total=10000, elapsed=10, unit_scale=False)
        assert '1.50K' not in out
        assert '1500' in out


# ---------- unit ----------

class TestUnit:
    def test_custom_unit_in_r_bar(self):
        out = tqdm.format_meter(n=10, total=100, elapsed=1, unit='B')
        # r_bar contains '/100B'? No — total_fmt shows just number, unit goes
        # in rate (rate_fmt ends with unit/s when rate>=1)
        assert 'B/s' in out

    def test_custom_unit_no_total(self):
        out = tqdm.format_meter(n=10, total=None, elapsed=2, unit='epoch')
        assert '10epoch' in out
        assert 'epoch/s' in out


# ---------- prefix ----------

class TestPrefix:
    def test_prefix_in_l_bar(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=1, prefix='Epoch ')
        # l_bar = 'Epoch ' + '50%|'
        assert 'Epoch ' in out

    def test_empty_prefix(self):
        out = tqdm.format_meter(n=50, total=100, elapsed=1, prefix='')
        # Should still contain percentage
        assert '50%' in out


# ---------- remaining / ETA ----------

class TestRemaining:
    def test_remaining_known(self):
        # n=0, total=100, elapsed=10 -> rate=0 -> unknown
        # use rate override to get nonzero remaining
        out = tqdm.format_meter(
            n=50, total=100, elapsed=10, rate=5
        )
        # remaining = 50/5 = 10s = 0:00:10
        assert '0:00:10' in out

    def test_remaining_unknown_when_no_rate(self):
        out = tqdm.format_meter(n=0, total=100, elapsed=0)
        assert '?' in out


# ---------- format_interval helper ----------

class TestFormatInterval:
    def test_seconds_only(self):
        assert tqdm.format_interval(45) == '0:00:45'

    def test_minutes(self):
        assert tqdm.format_interval(125) == '0:02:05'

    def test_hours(self):
        assert tqdm.format_interval(3661) == '1:01:01'

    def test_float(self):
        assert tqdm.format_interval(1.5) == '0:00:01'


# ---------- format_sizeof helper ----------

class TestFormatSizeof:
    def test_small(self):
        assert tqdm.format_sizeof(999) == '999'

    def test_kilo(self):
        result = tqdm.format_sizeof(1500)
        assert result == '1.50K'

    def test_mega(self):
        result = tqdm.format_sizeof(2500000)
        assert result == '2.50M'

    def test_giga(self):
        result = tqdm.format_sizeof(3_000_000_000)
        assert result == '3.00G'
