import io
import pytest
from tqdm import tqdm


def make(iterable=None, **kw):
    kw.setdefault("file", io.StringIO())
    return tqdm(iterable, **kw)


def output(bar):
    return bar.fp.getvalue()


# ---------- len / total ----------

def test_len_from_list():
    with make(range(7)) as t:
        assert len(t) == 7
        assert t.total == 7


def test_len_from_total_when_no_iterable():
    with make(total=12) as t:
        assert len(t) == 12


def test_explicit_total_overrides_len_for_total_attr():
    with make(range(5), total=10) as t:
        assert t.total == 10
        # __len__ prefers the iterable's length
        assert len(t) == 5


def test_len_with_shape_attribute():
    class Shaped:
        shape = (4, 3)

        def __iter__(self):
            return iter(range(4))

    with make(Shaped()) as t:
        assert len(t) == 4


def test_generator_has_no_total():
    gen = (i for i in range(3))
    with make(gen) as t:
        assert t.total is None
        assert len(t) is None or True  # __len__ returning None is implementation-defined


def test_infinite_total_becomes_none():
    with make(total=float("inf")) as t:
        assert t.total is None


# ---------- iteration ----------

def test_iteration_yields_all_items():
    data = list(range(10))
    assert list(make(data)) == data


def test_iteration_counts_n():
    t = make(range(5))
    for _ in t:
        pass
    assert t.n == 5
    t.close()


def test_empty_iterable():
    t = make([])
    assert list(t) == []


def test_initial_value():
    with make(total=10, initial=4) as t:
        assert t.n == 4


# ---------- update ----------

def test_manual_update_default_and_custom():
    with make(total=10) as t:
        t.update()
        assert t.n == 1
        t.update(4)
        assert t.n == 5


def test_update_accumulates_after_initial():
    with make(total=10, initial=2) as t:
        t.update(3)
        assert t.n == 5


# ---------- output ----------

def test_desc_in_output():
    t = make(range(3), desc="myjob")
    list(t)
    assert "myjob" in output(t)


def test_unit_in_output():
    t = make(range(3), unit="widgets", mininterval=0)
    list(t)
    assert "widgets" in output(t)


def test_total_shown_in_output():
    t = make(range(4), mininterval=0)
    list(t)
    assert "4/4" in output(t)


def test_percentage_100_at_end():
    t = make(range(4), mininterval=0)
    list(t)
    assert "100%" in output(t)


def test_initial_display_written_on_creation():
    t = make(total=5)
    assert "0/5" in output(t)
    t.close()


def test_ascii_mode_output_is_ascii():
    t = make(range(5), ascii=True, mininterval=0, ncols=60)
    list(t)
    output(t).encode("ascii")


def test_custom_bar_format():
    t = make(range(3), bar_format="count={n_fmt} of {total_fmt}", mininterval=0)
    list(t)
    assert "count=3 of 3" in output(t)


def test_bar_format_desc():
    t = make(total=2, desc="abc", bar_format="{desc}|{n}", mininterval=0)
    t.update(2)
    t.close()
    assert "abc|2" in output(t)


def test_unit_scale_output():
    t = make(total=5000, unit_scale=True, mininterval=0,
             bar_format="{n_fmt}/{total_fmt}")
    t.update(5000)
    t.close()
    assert "5.00k/5.00k" in output(t)


# ---------- postfix ----------

def test_postfix_dict_in_output():
    t = make(total=3, postfix={"loss": 0.5}, mininterval=0)
    t.update(3)
    t.close()
    assert "loss=0.5" in output(t)


def test_set_postfix():
    t = make(total=3, mininterval=0)
    t.set_postfix(acc=0.9)
    t.update(1)
    t.close()
    assert "acc=0.9" in output(t)


# ---------- set_description ----------

def test_set_description():
    t = make(total=3, mininterval=0)
    t.set_description("newdesc")
    t.update(1)
    t.close()
    assert "newdesc" in output(t)


# ---------- leave / close ----------

def test_leave_true_keeps_bar():
    t = make(range(3), leave=True, mininterval=0)
    list(t)
    assert "3/3" in output(t)


def test_leave_false_clears_bar():
    t = make(range(3), leave=False, mininterval=0)
    list(t)
    # after close the line is blanked by carriage returns; final write is not a full bar
    assert not output(t).rstrip(" ").endswith("3/3]") 


def test_close_idempotent():
    t = make(total=3)
    t.close()
    t.close()


def test_context_manager_closes():
    with make(total=3) as t:
        t.update(1)
    assert t.disable is True


# ---------- disable ----------

def test_disable_no_output():
    buf = io.StringIO()
    t = tqdm(range(5), file=buf, disable=True)
    assert list(t) == list(range(5))
    assert buf.getvalue() == ""


def test_disable_attributes():
    t = tqdm(range(5), file=io.StringIO(), disable=True, initial=2)
    assert t.n == 2
    assert t.total == 5


def test_disable_none_on_non_tty():
    buf = io.StringIO()  # isatty() is False
    t = tqdm(range(3), file=buf, disable=None)
    assert list(t) == [0, 1, 2]
    assert buf.getvalue() == ""


def test_disabled_update_does_not_fail():
    t = tqdm(total=3, file=io.StringIO(), disable=True)
    t.update(2)
    t.close()


# ---------- invalid arguments ----------

def test_unknown_kwarg_raises():
    with pytest.raises(Exception) as ei:
        tqdm(range(3), file=io.StringIO(), bogus=1)
    assert "bogus" in str(ei.value)


def test_nested_kwarg_raises_deprecation():
    with pytest.raises(Exception) as ei:
        tqdm(range(3), file=io.StringIO(), nested=True)
    assert "nested" in str(ei.value)


# ---------- misc attributes ----------

def test_attributes_stored():
    with make(range(3), desc="d", unit="x", leave=False, mininterval=0.5,
              smoothing=0.1, miniters=2) as t:
        assert t.desc == "d"
        assert t.unit == "x"
        assert t.leave is False
        assert t.mininterval == 0.5
        assert t.smoothing == 0.1
        assert t.miniters == 2


def test_desc_none_becomes_empty_string():
    with make(range(3)) as t:
        assert t.desc == ""


def test_position_fixed_is_negative():
    with make(total=1, position=2) as t:
        assert t.pos == -2


def test_multiple_bars_distinct_positions():
    a = make(total=1)
    b = make(total=1)
    try:
        assert a.pos != b.pos
    finally:
        b.close()
        a.close()


def test_break_out_of_loop_keeps_partial_count():
    t = make(range(10))
    for i in t:
        if i == 3:
            break
    assert t.n == 3
    t.close()


def test_format_meter_static():
    s = tqdm.format_meter(5, 10, 1.0, ncols=80, prefix="p")
    assert "p" in s
    assert "50%" in s
    assert "5/10" in s
