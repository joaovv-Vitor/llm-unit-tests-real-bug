import pytest
from tqdm import tqdm

fm = tqdm.format_meter


def test_basic_bar_with_total():
    out = fm(5, 10, 10)
    assert out.startswith(' 50%|')
    assert '| 5/10 [00:10<00:10,  0.50it/s]' in out
    assert out.endswith(']')


def test_default_bar_width_without_ncols():
    out = fm(0, 10, 1)
    l, rest = out.split('|', 1)
    bar = rest.split('|')[0]
    assert l == '  0%'
    assert len(bar) == 10


def test_full_bar_ascii():
    out = fm(10, 10, 10, ncols=40, ascii=True)
    assert '100%|' in out
    assert '##########' in out
    assert len(out) <= 40


def test_ncols_limits_width():
    out = fm(3, 10, 3, ncols=50)
    assert len(out) <= 50
    assert out.startswith(' 30%|')


def test_ncols_zero_no_bar():
    out = fm(5, 10, 10, ncols=0)
    assert out == ' 50%| 5/10 [00:10<00:10,  0.50it/s]'


def test_prefix_adds_colon():
    out = fm(5, 10, 10, prefix='desc')
    assert out.startswith('desc:  50%|')


def test_prefix_with_colon_not_duplicated():
    out = fm(5, 10, 10, prefix='desc: ')
    assert out.startswith('desc:  50%|')
    assert 'desc: : ' not in out


def test_no_total_basic_stats():
    out = fm(5, None, 10)
    assert out == '5it [00:10,  0.50it/s]'


def test_no_total_with_prefix():
    out = fm(5, None, 10, prefix='abc')
    assert out == 'abc: 5it [00:10,  0.50it/s]'


def test_n_exceeds_total_treated_as_unknown():
    out = fm(11, 10, 11)
    assert out == '11it [00:11,  1.00it/s]'


def test_n_slightly_over_total_within_tolerance():
    out = fm(10.4, 10, 10)
    assert '%|' in out


def test_custom_unit():
    out = fm(5, None, 10, unit='img')
    assert out == '5img [00:10,  0.50img/s]'


def test_inverse_rate_when_slow():
    out = fm(1, 10, 4)
    assert 's/it' in out
    assert ' 4.00s/it' in out


def test_manual_rate_override():
    out = fm(5, 10, 10, rate=2.0)
    assert ' 2.00it/s' in out
    assert '<00:03' in out


def test_zero_elapsed_unknown_rate():
    out = fm(0, 10, 0)
    assert '00:00<?' in out
    assert '?it/s' in out


def test_unit_scale_true():
    out = fm(1500, 3000, 1, unit_scale=True)
    assert '1.50k/3.00k' in out
    assert '1.50kit/s' in out


def test_unit_scale_numeric_scales_values():
    out = fm(5, 10, 10, unit_scale=2, ncols=0)
    assert '10/20' in out


def test_unit_divisor():
    out = fm(1024, 2048, 1, unit_scale=True, unit_divisor=1024)
    assert '1.00k/2.00k' in out


def test_postfix_string():
    out = fm(5, 10, 10, postfix='loss=1')
    assert out.endswith(', loss=1]')


def test_postfix_no_total():
    out = fm(5, None, 10, postfix='x=1')
    assert out == '5it [00:10,  0.50it/s, x=1]'


def test_bar_format_custom():
    out = fm(5, 10, 10, bar_format='{n_fmt}/{total_fmt} {percentage:.0f}%')
    assert out == '5/10 50%'


def test_bar_format_desc_removed_when_empty():
    out = fm(5, 10, 10, bar_format='{desc}: {n_fmt}')
    assert out == '5'


def test_bar_format_desc_present():
    out = fm(5, 10, 10, prefix='P', bar_format='{desc}: {n_fmt}')
    assert out == 'P: 5'


def test_bar_format_variables():
    out = fm(5, 10, 10, bar_format='{elapsed}|{remaining}|{rate_fmt}|{unit}|{total}')
    assert out == '00:10|00:10| 0.50it/s|it|10'


def test_bar_format_with_bar_and_ncols():
    out = fm(5, 10, 10, ncols=30, bar_format='{bar}|end')
    assert len(out) <= 30
    assert out.endswith('|end')


def test_bar_format_without_total():
    out = fm(5, None, 10, bar_format='{n_fmt}it {elapsed}')
    assert out == '5it 00:10'


def test_bar_format_without_total_with_bar():
    out = fm(5, None, 10, bar_format='{l_bar}{bar}|', ncols=20)
    assert len(out) <= 20


def test_extra_kwargs_in_bar_format():
    out = fm(5, 10, 10, bar_format='{foo}-{n_fmt}', foo='bar')
    assert out == 'bar-5'


def test_hours_format():
    out = fm(1, 10, 3661)
    assert '1:01:01' in out


def test_partial_bar_unicode_chars():
    out = fm(5, 10, 10, ncols=0 or None)
    bar = out.split('|')[1]
    assert len(bar) == 10
    assert bar.startswith('█████')
    assert bar.strip() == '█████'


def test_partial_bar_ascii_chars():
    out = fm(5, 10, 10, ascii=True)
    bar = out.split('|')[1]
    assert bar.startswith('#####')
    assert len(bar) == 10


def test_custom_ascii_charset():
    out = fm(10, 10, 10, ascii='.#')
    bar = out.split('|')[1]
    assert set(bar) == {'#'}
