import io
import pytest
from tqdm import tqdm


def make(*args, **kwargs):
    """Cria um tqdm que escreve em um StringIO e retorna (barra, buffer)."""
    buf = io.StringIO()
    kwargs.setdefault("file", buf)
    kwargs.setdefault("ascii", True)
    kwargs.setdefault("ncols", 80)
    return tqdm(*args, **kwargs), buf


# ---------- Iteração ----------

def test_iterates_all_items_in_order():
    buf = io.StringIO()
    result = list(tqdm([1, 2, 3, 4], file=buf, ascii=True))
    assert result == [1, 2, 3, 4]


def test_iterates_generator_without_len():
    buf = io.StringIO()
    result = list(tqdm((i for i in range(5)), file=buf, ascii=True))
    assert result == [0, 1, 2, 3, 4]


def test_iterates_empty_iterable():
    buf = io.StringIO()
    assert list(tqdm([], file=buf, ascii=True)) == []


def test_n_equals_count_after_iteration():
    bar, _ = make(range(7))
    for _ in bar:
        pass
    assert bar.n == 7
    bar.close()


# ---------- total ----------

def test_total_inferred_from_len():
    bar, _ = make([1, 2, 3])
    assert bar.total == 3
    bar.close()


def test_total_none_for_generator():
    bar, _ = make(i for i in range(3))
    assert bar.total is None
    bar.close()


def test_explicit_total_overrides_len():
    bar, _ = make([1, 2, 3], total=10)
    assert bar.total == 10
    bar.close()


def test_infinite_total_becomes_none():
    bar, _ = make(total=float("inf"))
    assert bar.total is None
    bar.close()


# ---------- __len__ ----------

def test_len_of_list():
    bar, _ = make([1, 2, 3, 4])
    assert len(bar) == 4
    bar.close()


def test_len_of_range():
    bar, _ = make(range(12))
    assert len(bar) == 12
    bar.close()


def test_len_without_iterable_uses_total():
    bar, _ = make(total=25)
    assert len(bar) == 25
    bar.close()


def test_len_uses_shape_when_available():
    class Shaped:
        shape = (6, 2)

        def __iter__(self):
            return iter(range(6))

    bar, _ = make(Shaped(), total=6)
    assert len(bar) == 6
    bar.close()


# ---------- update manual ----------

def test_manual_update_default_increment():
    bar, _ = make(total=10)
    bar.update()
    assert bar.n == 1
    bar.close()


def test_manual_update_custom_increment():
    bar, _ = make(total=10)
    bar.update(3)
    bar.update(4)
    assert bar.n == 7
    bar.close()


def test_initial_value():
    bar, _ = make(total=10, initial=4)
    assert bar.n == 4
    bar.update(2)
    assert bar.n == 6
    bar.close()


# ---------- saída ----------

def test_output_contains_description():
    bar, buf = make(total=5, desc="Trabalho")
    bar.close()
    assert "Trabalho" in buf.getvalue()


def test_output_contains_counts_and_percentage():
    bar, buf = make(total=4, mininterval=0, miniters=1)
    bar.update(2)
    bar.close()
    out = buf.getvalue()
    assert "2/4" in out
    assert "50%" in out


def test_output_contains_custom_unit():
    bar, buf = make(total=4, unit="img", mininterval=0, miniters=1)
    bar.update(1)
    bar.close()
    assert "img" in buf.getvalue()


def test_desc_attribute_defaults_to_empty():
    bar, _ = make(total=1)
    assert bar.desc == ""
    bar.close()


def test_postfix_dict_shown():
    bar, buf = make(total=2, postfix={"loss": "0.5"}, mininterval=0, miniters=1)
    bar.update(1)
    bar.close()
    assert "loss=0.5" in buf.getvalue()


def test_custom_bar_format():
    bar, buf = make(total=2, bar_format="CUSTOM {n_fmt}/{total_fmt}",
                    mininterval=0, miniters=1)
    bar.update(1)
    bar.close()
    assert "CUSTOM 1/2" in buf.getvalue()


# ---------- leave ----------

def test_leave_true_keeps_output():
    bar, buf = make(total=2, leave=True, mininterval=0, miniters=1)
    bar.update(2)
    bar.close()
    assert "2/2" in buf.getvalue().split("\r")[-1] or "2/2" in buf.getvalue()


def test_leave_false_clears_last_line():
    bar, buf = make(total=2, leave=False, mininterval=0, miniters=1)
    bar.update(2)
    bar.close()
    last = buf.getvalue().split("\r")[-1]
    assert "2/2" not in last


# ---------- disable ----------

def test_disable_produces_no_output():
    buf = io.StringIO()
    result = list(tqdm([1, 2, 3], file=buf, disable=True))
    assert result == [1, 2, 3]
    assert buf.getvalue() == ""


def test_disable_keeps_total_and_initial():
    bar = tqdm(total=5, initial=2, disable=True, file=io.StringIO())
    assert bar.total == 5
    assert bar.n == 2
    assert bar.disable is True


def test_disable_none_on_non_tty():
    buf = io.StringIO()  # isatty() -> False
    bar = tqdm(total=3, disable=None, file=buf)
    assert bar.disable is True
    assert buf.getvalue() == ""


# ---------- argumentos inválidos ----------

def test_unknown_kwarg_raises():
    with pytest.raises(Exception) as exc:
        tqdm(total=3, file=io.StringIO(), foo=1)
    assert "foo" in str(exc.value)


def test_nested_kwarg_raises_deprecation():
    with pytest.raises(Exception) as exc:
        tqdm(total=3, file=io.StringIO(), nested=True)
    assert "nested" in str(exc.value) or "position" in str(exc.value)


# ---------- atributos ----------

def test_stored_attributes():
    bar, _ = make(total=3, unit="B", unit_scale=True, unit_divisor=1024,
                  mininterval=0.5, maxinterval=5, smoothing=0.1, leave=False)
    assert bar.unit == "B"
    assert bar.unit_scale is True
    assert bar.unit_divisor == 1024
    assert bar.mininterval == 0.5
    assert bar.maxinterval == 5
    assert bar.smoothing == 0.1
    assert bar.leave is False
    bar.close()


def test_miniters_none_enables_dynamic():
    bar, _ = make(total=3)
    assert bar.dynamic_miniters is True
    bar.close()


def test_miniters_explicit_disables_dynamic():
    bar, _ = make(total=3, miniters=2)
    assert bar.dynamic_miniters is False
    assert bar.miniters == 2
    bar.close()


def test_smoothing_none_becomes_zero():
    bar, _ = make(total=3, smoothing=None)
    assert bar.smoothing == 0
    bar.close()


def test_mininterval_none_becomes_zero():
    bar, _ = make(total=3, mininterval=None)
    assert bar.mininterval == 0
    bar.close()


# ---------- contexto ----------

def test_context_manager_closes():
    buf = io.StringIO()
    with tqdm(total=2, file=buf, ascii=True) as bar:
        bar.update(2)
        assert bar.n == 2
    assert buf.getvalue() != ""


# ---------- posição ----------

def test_fixed_position_is_negative():
    bar, _ = make(total=2, position=2)
    assert bar.pos == -2
    bar.close()


def test_auto_positions_differ_for_concurrent_bars():
    b1, _ = make(total=2)
    b2, _ = make(total=2)
    assert b1.pos != b2.pos
    b2.close()
    b1.close()
