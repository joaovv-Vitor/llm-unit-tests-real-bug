import io
import pytest
from tqdm import tqdm
from tqdm import TqdmKeyError


def make(iterable=None, **kw):
    """Cria uma barra escrevendo em StringIO, com saída ASCII."""
    f = io.StringIO()
    kw.setdefault("file", f)
    kw.setdefault("ascii", True)
    kw.setdefault("ncols", 80)
    return tqdm(iterable, **kw), f


# ---------- Iteração ----------

def test_iterates_all_items_in_order():
    bar, _ = make(range(5))
    assert list(bar) == [0, 1, 2, 3, 4]


def test_iterating_list_preserves_values():
    data = ["a", "b", "c"]
    bar, _ = make(data)
    assert [x for x in bar] == data


def test_n_equals_count_after_iteration():
    bar, _ = make(range(7))
    for _ in bar:
        pass
    assert bar.n == 7


def test_empty_iterable():
    bar, _ = make([])
    assert list(bar) == []
    assert bar.n == 0


def test_generator_iteration():
    bar, _ = make((i * 2 for i in range(3)))
    assert list(bar) == [0, 2, 4]


# ---------- __len__ / total ----------

def test_len_from_list():
    bar, _ = make([1, 2, 3, 4])
    assert len(bar) == 4


def test_len_from_range():
    bar, _ = make(range(10))
    assert len(bar) == 10


def test_total_inferred_from_iterable():
    bar, _ = make(range(6))
    assert bar.total == 6


def test_explicit_total_overrides_len():
    bar, _ = make(range(6), total=100)
    assert bar.total == 100


def test_len_without_iterable_uses_total():
    bar, _ = make(total=42)
    assert len(bar) == 42


def test_len_with_shape_attribute():
    class Arr:
        shape = (9, 3)

        def __iter__(self):
            return iter(range(9))

    bar, _ = make(Arr())
    assert len(bar) == 9


def test_generator_total_is_none():
    bar, _ = make((i for i in range(3)))
    assert bar.total is None


def test_len_of_generator_returns_total_attr():
    bar, _ = make((i for i in range(3)), total=3)
    assert len(bar) == 3


# ---------- Atualização manual ----------

def test_manual_update_default_increment():
    bar, _ = make(total=10)
    bar.update()
    assert bar.n == 1


def test_manual_update_custom_increment():
    bar, _ = make(total=10)
    bar.update(3)
    bar.update(2)
    assert bar.n == 5


def test_initial_value():
    bar, _ = make(total=10, initial=4)
    assert bar.n == 4
    bar.update(1)
    assert bar.n == 5


def test_close_is_idempotent():
    bar, _ = make(total=3)
    bar.update(3)
    bar.close()
    bar.close()


# ---------- Atributos de configuração ----------

def test_desc_stored():
    bar, _ = make(total=1, desc="Working")
    assert bar.desc == "Working"


def test_desc_default_empty():
    bar, _ = make(total=1)
    assert bar.desc == ""


def test_unit_stored():
    bar, _ = make(total=1, unit="B")
    assert bar.unit == "B"


def test_default_unit_is_it():
    bar, _ = make(total=1)
    assert bar.unit == "it"


def test_leave_stored():
    bar, _ = make(total=1, leave=False)
    assert bar.leave is False


def test_defaults():
    bar, _ = make(total=1)
    assert bar.leave is True
    assert bar.mininterval == 0.1
    assert bar.maxinterval == 10.0
    assert bar.smoothing == 0.3
    assert bar.unit_scale is False
    assert bar.unit_divisor == 1000
    assert bar.disable is False


def test_miniters_none_enables_dynamic():
    bar, _ = make(total=1)
    assert bar.miniters == 0
    assert bar.dynamic_miniters is True


def test_miniters_given_disables_dynamic():
    bar, _ = make(total=1, miniters=5)
    assert bar.miniters == 5
    assert bar.dynamic_miniters is False


def test_none_mininterval_becomes_zero():
    bar, _ = make(total=1, mininterval=None)
    assert bar.mininterval == 0


def test_none_maxinterval_becomes_zero():
    bar, _ = make(total=1, maxinterval=None)
    assert bar.maxinterval == 0


def test_none_smoothing_becomes_zero():
    bar, _ = make(total=1, smoothing=None)
    assert bar.smoothing == 0


def test_file_stored():
    bar, f = make(total=1)
    assert bar.fp is f


def test_ncols_stored():
    bar, _ = make(total=1, ncols=50)
    assert bar.ncols == 50


# ---------- Saída ----------

def test_initial_output_written():
    bar, f = make(total=10, desc="Init")
    assert "Init" in f.getvalue()
    assert "0/10" in f.getvalue()


def test_output_shows_final_count():
    bar, f = make(range(5), desc="Loop", mininterval=0)
    for _ in bar:
        pass
    assert "5/5" in f.getvalue()
    assert "100%" in f.getvalue()


def test_output_contains_unit():
    bar, f = make(range(3), unit="img", mininterval=0)
    list(bar)
    assert "img" in f.getvalue()


def test_output_contains_percentage_on_manual_update():
    bar, f = make(total=4, mininterval=0, miniters=1)
    bar.update(2)
    bar.close()
    assert "50%" in f.getvalue()


def test_bar_format_custom():
    bar, f = make(total=2, bar_format="XX{n_fmt}-{total_fmt}XX")
    bar.update(1)
    bar.close()
    assert "XX1-2XX" in f.getvalue()


def test_postfix_dict_in_output():
    bar, f = make(total=2, postfix={"loss": 0.5})
    bar.close()
    assert "loss=0.5" in f.getvalue()


def test_set_postfix_updates_output():
    bar, f = make(total=2)
    bar.set_postfix(acc=1)
    bar.refresh()
    assert "acc=1" in f.getvalue()


def test_set_description():
    bar, f = make(total=2)
    bar.set_description("NewDesc")
    assert bar.desc.startswith("NewDesc")
    assert "NewDesc" in f.getvalue()


def test_leave_false_clears_bar():
    bar, f = make(total=2, leave=False)
    bar.update(2)
    bar.close()
    assert f.getvalue().endswith("\r") or f.getvalue().rstrip(" ").endswith("\r")


def test_unit_scale_output():
    bar, f = make(total=10000, unit_scale=True, mininterval=0, miniters=1)
    bar.update(5000)
    bar.close()
    assert "5.00k" in f.getvalue() or "5k" in f.getvalue()


def test_initial_without_total_output():
    bar, f = make(initial=3)
    bar.close()
    assert "3" in f.getvalue()


# ---------- Desabilitado ----------

def test_disable_no_output():
    bar, f = make(range(3), disable=True)
    assert list(bar) == [0, 1, 2]
    assert f.getvalue() == ""


def test_disable_flag_set():
    bar, _ = make(range(3), disable=True)
    assert bar.disable is True


def test_disable_update_noop():
    bar, f = make(total=5, disable=True)
    bar.update(2)
    bar.close()
    assert f.getvalue() == ""


def test_disable_none_on_non_tty():
    bar, f = make(range(3), disable=None)
    assert bar.disable is True
    assert f.getvalue() == ""
    assert list(bar) == [0, 1, 2]


def test_disable_len_still_works():
    bar, _ = make([1, 2, 3], disable=True)
    assert len(bar) == 3


def test_disable_initial_sets_n():
    bar, _ = make(total=5, disable=True, initial=2)
    assert bar.n == 2


# ---------- Argumentos inválidos ----------

def test_unknown_kwarg_raises_key_error():
    with pytest.raises(TqdmKeyError):
        tqdm(range(3), file=io.StringIO(), bogus=1)


def test_nested_kwarg_raises_deprecation():
    from tqdm import TqdmDeprecationWarning
    with pytest.raises(TqdmDeprecationWarning):
        tqdm(range(3), file=io.StringIO(), nested=True)


# ---------- Context manager / posição ----------

def test_context_manager():
    f = io.StringIO()
    with tqdm(total=3, file=f, ascii=True) as bar:
        bar.update(3)
        assert bar.n == 3
    assert "3/3" in f.getvalue()


def test_context_manager_with_iteration():
    f = io.StringIO()
    with tqdm(range(4), file=f, ascii=True, mininterval=0) as bar:
        assert list(bar) == [0, 1, 2, 3]


def test_explicit_position_is_negative_internal():
    bar, _ = make(total=1, position=2)
    assert bar.pos == -2


def test_automatic_positions_increase():
    b1, _ = make(total=1)
    b2, _ = make(total=1)
    assert b2.pos == b1.pos + 1
    b2.close()
    b1.close()


def test_tqdm_is_comparable():
    b1, _ = make(total=1)
    b2, _ = make(total=1)
    assert (b1 < b2) in (True, False)
    b1.close()
    b2.close()
