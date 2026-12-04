# test_format_meter.py
import pytest
from tqdm import tqdm

FULL = u'\u2588'


def fm(*args, **kwargs):
    return tqdm.format_meter(*args, **kwargs)


# ---------- sem total ----------

def test_no_total_basic():
    assert fm(10, None, 10) == '10it [00:10,  1.00it/s]'


def test_no_total_zero_total_treated_as_unknown():
    assert fm(10, 0, 10) == '10it [00:10,  1.00it/s]'


def test_n_greater_than_total_drops_total():
    out = fm(11, 10, 11)
    assert out == '11it [00:11,  1.00it/s]'
    assert '|' not in out


def test_no_total_prefix_and_unit():
    out = fm(10, None, 10, prefix='abc ', unit='B')
    assert out == 'abc 10B [00:10,  1.00B/s]'


def test_no_total_inverted_rate_when_slow():
    assert fm(1, None, 4) == '1it [00:04,  4.00s/it]'


def test_no_total_unknown_rate_and_hours():
    assert fm(0, None, 3661) == '0it [1:01:01, ?it/s]'


def test_manual_rate_override():
    out = fm(5, None, 5, rate=5)
    assert out.endswith(' 5.00it/s]')


def test_unit_scale_no_total():
    out = fm(1500, None, 1, unit_scale=True)
    assert out.startswith('1.50Kit [')
    assert 'K' in out.split(',', 1)[1]


# ---------- com total ----------

def test_ncols_zero_only_stats():
    assert fm(5, 10, 5, ncols=0) == ' 50% 5/10 [00:05<00:05,  1.00it/s]'


def test_ncols_zero_unknown_rate():
    assert fm(0, 10, 0, ncols=0) == '  0% 0/10 [00:00<?, ?it/s]'


def test_default_unicode_bar_half():
    assert fm(5, 10, 5) == ' 50%|' + FULL * 5 + ' ' * 5 + '| 5/10 [00:05<00:05,  1.00it/s]'


def test_ascii_bar_half():
    assert fm(5, 10, 5, ascii=True) == ' 50%|#####     | 5/10 [00:05<00:05,  1.00it/s]'


def test_complete_bar():
    assert fm(10, 10, 10) == '100%|' + FULL * 10 + '| 10/10 [00:10<00:00,  1.00it/s]'


def test_empty_bar():
    out = fm(0, 10, 0)
    bar = out.split('|')[1]
    assert bar == ' ' * 10
    assert out.startswith('  0%|')


def test_ascii_fractional_bar():
    bar = fm(1, 8, 1, ascii=True).split('|')[1]
    assert bar == '#' + '2' + ' ' * 8


def test_unicode_fractional_bar():
    bar = fm(1, 8, 1).split('|')[1]
    assert bar == FULL + u'\u258e' + ' ' * 8
    assert len(bar) == 10


@pytest.mark.parametrize('ascii_flag', [True, False])
@pytest.mark.parametrize('ncols', [40, 60, 80])
def test_ncols_total_width(ncols, ascii_flag):
    out = fm(5, 10, 5, ncols=ncols, ascii=ascii_flag)
    assert len(out) == ncols


def test_prefix_with_total():
    out = fm(5, 10, 5, ncols=0, prefix='desc: ')
    assert out.startswith('desc: ')
    assert out == 'desc:  50% 5/10 [00:05<00:05,  1.00it/s]'


def test_prefix_counted_in_ncols():
    out = fm(5, 10, 5, ncols=60, prefix='desc: ')
    assert len(out) == 60
    assert out.startswith('desc: ')


def test_rate_override_with_total():
    out = fm(5, 10, 5, ncols=0, rate=5)
    assert out == ' 50% 5/10 [00:05<00:01,  5.00it/s]'


def test_inverted_rate_with_total():
    out = fm(1, 10, 4, ncols=0)
    assert out.endswith(', 4.00s/it]') or out.endswith(',  4.00s/it]')
    assert 's/it]' in out


def test_custom_unit_with_total():
    out = fm(5, 10, 5, ncols=0, unit='B')
    assert out.endswith(' 1.00B/s]')


# ---------- bar_format ----------

def test_bar_format_without_bar_placeholder():
    assert fm(5, 10, 5, bar_format='{n_fmt}/{total_fmt}') == '5/10'


def test_bar_format_fields():
    out = fm(5, 10, 5, prefix='p', bar_format='{desc}|{n}|{total}|{elapsed}|{remaining}|{rate_fmt}')
    assert out == 'p|5|10|00:05|00:05| 1.00it/s'


def test_bar_format_percentage():
    assert fm(5, 10, 5, bar_format='{percentage:3.0f}%') == ' 50%'


def test_bar_format_ignored_when_no_total():
    assert fm(10, None, 10, bar_format='{n_fmt}') == '10it [00:10,  1.00it/s]'


def test_unit_scale_with_total():
    out = fm(500, 1000, 5, ncols=0, unit_scale=True)
    assert out.startswith('')
    assert '500' in out and '1.00K' in out
    assert '50%' in out
