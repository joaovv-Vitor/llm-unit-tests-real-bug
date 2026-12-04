import pytest
from tqdm import tqdm

fm = tqdm.format_meter


def test_basic_with_total_ascii_bar():
    out = fm(5, 10, 5, ncols=40, ascii=True)
    assert out.startswith(" 50%|")
    assert "| 5/10 [00:05<00:05," in out
    assert "1.00it/s" in out
    assert len(out) <= 40


def test_no_total_no_bar():
    out = fm(7, None, 7)
    assert out == "7it [00:07,  1.00it/s]"


def test_no_total_with_prefix():
    out = fm(7, None, 7, prefix="foo")
    assert out.startswith("foo: 7it [00:07")


def test_total_unknown_when_n_exceeds_total():
    out = fm(20, 10, 10)
    assert out == "20it [00:10,  2.00it/s]"
    assert "%" not in out


def test_float_imprecision_allowed():
    out = fm(10.4, 10, 10, ncols=0)
    assert "%" in out


def test_ncols_zero_stats_only():
    out = fm(5, 10, 5, ncols=0)
    assert out == " 50%| 5/10 [00:05<00:05,  1.00it/s]"


def test_ncols_zero_with_prefix():
    out = fm(5, 10, 5, ncols=0, prefix="desc")
    assert out.startswith("desc:  50%|")


def test_prefix_with_colon_not_duplicated():
    out = fm(5, 10, 5, ncols=0, prefix="desc: ")
    assert out.startswith("desc:  50%")
    assert "desc: : " not in out


def test_postfix_string():
    out = fm(5, 10, 5, ncols=0, postfix="loss=1")
    assert out.endswith(", loss=1]")


def test_postfix_none_or_empty():
    out = fm(5, 10, 5, ncols=0, postfix="")
    assert out.endswith("it/s]")


def test_unit():
    out = fm(5, 10, 5, ncols=0, unit="B")
    assert "B/s]" in out


def test_unit_scale_true():
    out = fm(1500, 3000, 1, ncols=0, unit_scale=True)
    assert "1.50k/3.00k" in out
    assert "1.50kit/s" in out


def test_unit_scale_custom_number():
    out = fm(5, 10, 5, ncols=0, unit_scale=2)
    assert " 50%|" in out
    assert "10/20" in out


def test_unit_divisor():
    out = fm(2048, 4096, 1, ncols=0, unit="B", unit_scale=True, unit_divisor=1024)
    assert "2.00k/4.00k" in out


def test_manual_rate_override():
    out = fm(5, 10, 5, ncols=0, rate=5)
    assert "<00:01," in out
    assert "5.00it/s" in out


def test_slow_rate_inverted():
    out = fm(1, 10, 4, ncols=0)
    assert "s/it" in out
    assert "4.00s/it" in out


def test_zero_elapsed_unknown_rate():
    out = fm(0, 10, 0, ncols=0)
    assert "<?, ?it/s]" in out
    assert out.startswith("  0%|")


def test_default_bar_width_ten_when_no_ncols():
    out = fm(5, 10, 5, ascii=True)
    bar = out.split("|")[1]
    assert len(bar) == 10
    assert bar.startswith("#####")
    assert bar.endswith("     ")


def test_ncols_limits_width():
    for n in (30, 50, 80):
        out = fm(3, 10, 3, ncols=n, ascii=True)
        assert len(out) <= n


def test_full_bar_ascii():
    out = fm(10, 10, 10, ncols=0)
    assert "100%" in out
    out = fm(10, 10, 10, ascii=True)
    assert out.split("|")[1] == "#" * 10


def test_empty_bar_ascii():
    out = fm(0, 10, 1, ascii=True)
    assert out.split("|")[1] == " " * 10


def test_unicode_bar_chars():
    out = fm(10, 10, 10)
    assert out.split("|")[1] == "█" * 10


def test_custom_ascii_charset():
    out = fm(5, 10, 5, ascii="-=")
    bar = out.split("|")[1]
    assert set(bar) <= set("-= ")
    assert len(bar) == 10


def test_bar_format_custom():
    out = fm(5, 10, 5, bar_format="{n_fmt}/{total_fmt} {percentage:.0f}%")
    assert out == "5/10 50%"


def test_bar_format_variables():
    out = fm(5, 10, 5, unit="B", bar_format="{unit}|{elapsed}|{remaining}|{rate_fmt}|{n}|{total}")
    assert out == "B|00:05|00:05| 1.00B/s|5|10"


def test_bar_format_desc_colon_removed_if_empty():
    out = fm(5, 10, 5, bar_format="{desc}: {n_fmt}")
    assert out == "5"


def test_bar_format_desc_with_prefix():
    out = fm(5, 10, 5, prefix="abc", bar_format="{desc}: {n_fmt}")
    assert out == "abc: 5"


def test_bar_format_with_bar_and_ncols():
    out = fm(5, 10, 5, ncols=30, ascii=True, bar_format="{bar}|{n_fmt}")
    assert len(out) == 30
    assert out.endswith("|5")


def test_bar_format_l_bar_r_bar():
    out = fm(5, 10, 5, ascii=True)
    expected = fm(5, 10, 5, ascii=True, bar_format="{l_bar}{bar}{r_bar}")
    assert out == expected


def test_bar_format_without_total():
    out = fm(5, None, 5, bar_format="{n_fmt}/{total_fmt}")
    assert out == "5/?"


def test_bar_format_without_total_with_bar():
    out = fm(5, None, 5, ncols=20, bar_format="{l_bar}{bar}|")
    assert len(out) <= 20
    assert out.startswith("|")


def test_extra_kwargs_in_bar_format():
    out = fm(5, 10, 5, bar_format="{custom}-{n_fmt}", custom="hello")
    assert out == "hello-5"


def test_bar_format_rate_inv_and_noinv():
    out = fm(1, 10, 4, bar_format="{rate_noinv_fmt}|{rate_inv_fmt}")
    assert out == " 0.25it/s| 4.00s/it"


def test_remaining_unknown_without_rate():
    out = fm(0, 10, 0, bar_format="{remaining}")
    assert out == "?"


def test_postfix_non_string_does_not_crash():
    out = fm(5, 10, 5, ncols=0, postfix={"a": 1})
    assert isinstance(out, str)


def test_elapsed_formatting_hours():
    out = fm(5, 10, 3661, ncols=0)
    assert "[1:01:01<" in out


def test_returns_str():
    assert isinstance(fm(1, 2, 1), str)
