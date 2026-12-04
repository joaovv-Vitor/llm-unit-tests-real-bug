import io
import pytest
from tqdm import tqdm


def make(*args, **kwargs):
    """Cria uma barra escrevendo em um StringIO, com ncols fixo."""
    out = io.StringIO()
    kwargs.setdefault("file", out)
    kwargs.setdefault("ncols", 80)
    kwargs.setdefault("ascii", True)
    return tqdm(*args, **kwargs), out


# ---------- __len__ ----------

def test_len_from_list():
    t, _ = make(range(10))
    assert len(t) == 10
    t.close()


def test_len_from_list_object():
    t, _ = make([1, 2, 3])
    assert len(t) == 3
    t.close()


def test_len_uses_shape_attribute():
    class Shaped:
        shape = (7, 3)

        def __iter__(self):
            return iter(range(7))

    t, _ = make(Shaped(), total=7)
    assert len(t) == 7
    t.close()


def test_len_without_iterable_uses_total():
    t, _ = make(total=42)
    assert len(t) == 42
    t.close()


def test_len_generator_uses_total():
    t, _ = make((i for i in range(5)), total=5)
    assert len(t) == 5
    t.close()


def test_len_generator_without_total_is_none():
    t, _ = make(i for i in range(5))
    assert t.total is None
    t.close()


def test_len_disabled_with_iterable():
    t = tqdm(range(4), disable=True)
    assert len(t) == 4


# ---------- iteração ----------

def test_iteration_yields_all_items():
    t, _ = make(range(5))
    assert list(t) == [0, 1, 2, 3, 4]


def test_iteration_updates_n():
    t, _ = make(range(5))
    for _i in t:
        pass
    assert t.n == 5


def test_iteration_preserves_order_and_values():
    data = ["a", "b", "c"]
    t, _ = make(data)
    assert [x for x in t] == data


def test_disabled_iteration_still_yields():
    t = tqdm(range(3), disable=True)
    assert list(t) == [0, 1, 2]


def test_disabled_produces_no_output():
    out = io.StringIO()
    list(tqdm(range(3), file=out, disable=True))
    assert out.getvalue() == ""


# ---------- parâmetros / atributos ----------

def test_total_inferred_from_len():
    t, _ = make([1, 2, 3, 4])
    assert t.total == 4
    t.close()


def test_explicit_total_overrides():
    t, _ = make([1, 2, 3], total=10)
    assert t.total == 10
    t.close()


def test_initial_sets_n():
    t, _ = make(total=10, initial=3)
    assert t.n == 3
    t.close()


def test_initial_when_disabled():
    t = tqdm(total=10, initial=4, disable=True)
    assert t.n == 4


def test_desc_stored():
    t, _ = make(total=1, desc="abc")
    assert t.desc == "abc"
    t.close()


def test_desc_default_empty():
    t, _ = make(total=1)
    assert t.desc == ""
    t.close()


def test_defaults_stored():
    t, _ = make(total=1)
    assert t.unit == "it"
    assert t.leave is True
    assert t.unit_scale is False
    assert t.unit_divisor == 1000
    assert t.mininterval == 0.1
    assert t.maxinterval == 10.0
    t.close()


def test_none_mininterval_becomes_zero():
    t, _ = make(total=1, mininterval=None)
    assert t.mininterval == 0
    t.close()


def test_none_smoothing_becomes_zero():
    t, _ = make(total=1, smoothing=None)
    assert t.smoothing == 0
    t.close()


def test_miniters_none_enables_dynamic():
    t, _ = make(total=1)
    assert t.miniters == 0
    assert t.dynamic_miniters is True
    t.close()


def test_miniters_given_disables_dynamic():
    t, _ = make(total=1, miniters=5)
    assert t.miniters == 5
    assert t.dynamic_miniters is False
    t.close()


def test_position_negative_pos():
    t, _ = make(total=1, position=2)
    assert t.pos == -2
    t.close()


def test_custom_unit_in_output():
    t, out = make(total=2, unit="img")
    t.update(1)
    t.close()
    assert "img" in out.getvalue()


# ---------- saída ----------

def test_initial_output_written():
    t, out = make(total=10, desc="work")
    assert "work" in out.getvalue()
    assert "0/10" in out.getvalue()
    t.close()


def test_full_iteration_output_shows_100_percent():
    t, out = make(range(4), mininterval=0, miniters=1)
    for _ in t:
        pass
    assert "100%" in out.getvalue()
    assert "4/4" in out.getvalue()


def test_repr_contains_progress():
    t, _ = make(total=10, desc="x")
    t.update(5)
    r = repr(t)
    assert "5/10" in r
    assert "50%" in r
    t.close()


def test_update_increments_n():
    t, _ = make(total=10)
    t.update(3)
    t.update(2)
    assert t.n == 5
    t.close()


def test_update_default_is_one():
    t, _ = make(total=10, mininterval=0, miniters=1)
    t.update()
    assert t.n == 1
    t.close()


def test_leave_false_clears_bar():
    t, out = make(total=2, leave=False, mininterval=0, miniters=1)
    t.update(2)
    t.close()
    assert out.getvalue().rstrip(" ").endswith("\r")


def test_bar_format_custom():
    t, out = make(total=4, bar_format="{n}/{total} custom", mininterval=0, miniters=1)
    t.update(2)
    t.close()
    assert "2/4 custom" in out.getvalue()


def test_postfix_dict_in_output():
    t, _ = make(total=4, postfix={"loss": 0.5})
    assert "loss=0.5" in repr(t)
    t.close()


def test_set_postfix():
    t, _ = make(total=4)
    t.set_postfix(acc=1)
    assert "acc=1" in repr(t)
    t.close()


def test_set_description():
    t, _ = make(total=4)
    t.set_description("novo")
    assert t.desc == "novo: " or t.desc == "novo"
    assert "novo" in repr(t)
    t.close()


# ---------- erros ----------

def test_unknown_kwarg_raises():
    out = io.StringIO()
    with pytest.raises(Exception) as ei:
        tqdm(total=1, file=out, bogus=1)
    assert "bogus" in str(ei.value)


def test_nested_kwarg_raises_deprecation():
    out = io.StringIO()
    with pytest.raises(Exception) as ei:
        tqdm(total=1, file=out, nested=True)
    assert "nested" in str(ei.value)


def test_disable_none_on_non_tty_disables():
    out = io.StringIO()  # isatty() -> False
    t = tqdm(range(3), file=out, disable=None)
    assert t.disable is True
    assert list(t) == [0, 1, 2]
    assert out.getvalue() == ""


# ---------- context manager ----------

def test_context_manager():
    out = io.StringIO()
    with tqdm(total=3, file=out, ncols=80, ascii=True) as t:
        t.update(3)
        assert t.n == 3
    assert "3/3" in out.getvalue()


def test_unit_scale_output():
    t, _ = make(total=10000, unit_scale=True)
    t.update(5000)
    r = repr(t)
    assert "5.00k" in r or "5k" in r
    t.close()
