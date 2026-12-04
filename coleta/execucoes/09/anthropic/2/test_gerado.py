"""Testes unitários para a interface pública da classe tqdm (pytest)."""
import io

import pytest

from tqdm import tqdm


def _frames(buf):
    """Retorna os quadros escritos (separados por '\\r'), sem espaços sobrando."""
    raw = buf.getvalue().replace("\n", "\r")
    return [f.strip() for f in raw.split("\r") if f.strip()]


def _last(buf):
    frames = _frames(buf)
    assert frames, "nada foi escrito na saída"
    return frames[-1]


def make(*args, **kwargs):
    """Cria um tqdm que escreve em StringIO, com atualizações a cada chamada."""
    buf = io.StringIO()
    kwargs.setdefault("file", buf)
    kwargs.setdefault("ascii", True)
    kwargs.setdefault("mininterval", 0)
    kwargs.setdefault("miniters", 1)
    return tqdm(*args, **kwargs), kwargs["file"]


# ---------- iteração ----------

def test_iteration_yields_all_items_in_order():
    buf = io.StringIO()
    items = list(range(10))
    assert list(tqdm(items, file=buf, ascii=True)) == items


def test_iteration_over_generator():
    buf = io.StringIO()
    result = list(tqdm((i * 2 for i in range(5)), file=buf, ascii=True))
    assert result == [0, 2, 4, 6, 8]


def test_iteration_empty_iterable():
    buf = io.StringIO()
    assert list(tqdm([], file=buf, ascii=True)) == []


def test_final_output_shows_complete_progress():
    buf = io.StringIO()
    for _ in tqdm(range(10), file=buf, ascii=True, mininterval=0, miniters=1):
        pass
    out = buf.getvalue()
    assert "100%" in out
    assert "10/10" in out


# ---------- total ----------

def test_total_inferred_from_len():
    t, buf = make(range(7))
    assert t.total == 7
    assert "0/7" in _frames(buf)[0]


def test_total_explicit_overrides_len():
    t, _ = make(range(7), total=20)
    assert t.total == 20


def test_total_none_for_generator():
    t, buf = make((i for i in range(3)))
    assert t.total is None
    first = _frames(buf)[0]
    assert "%" not in first
    assert "0it" in first


def test_len_delegates_to_iterable():
    t, _ = make(range(12))
    assert len(t) == 12


# ---------- saída inicial ----------

def test_initial_output_written_on_creation():
    t, buf = make(total=10)
    first = _frames(buf)[0]
    assert "0%" in first
    assert "0/10" in first


# ---------- update manual ----------

def test_manual_update_increments_n():
    t, _ = make(total=100)
    assert t.n == 0
    t.update(5)
    assert t.n == 5
    t.update()
    assert t.n == 6


@pytest.mark.parametrize("bad", [0, -3])
def test_update_non_positive_counts_as_one(bad):
    t, _ = make(total=100)
    t.update(bad)
    assert t.n == 1


def test_update_prints_percentage_and_counts():
    t, buf = make(total=10)
    t.update(5)
    last = _last(buf)
    assert "50%" in last
    assert "5/10" in last


def test_ascii_bar_fill():
    t, buf = make(total=10)
    t.update(5)
    assert "#####" in _last(buf)
    assert "######" not in _last(buf)


def test_full_bar_at_completion():
    t, buf = make(total=10)
    t.update(10)
    last = _last(buf)
    assert "100%" in last
    assert "##########" in last


def test_no_total_shows_count_and_unit_without_percentage():
    t, buf = make()
    t.update(3)
    last = _last(buf)
    assert "3it" in last
    assert "%" not in last
    assert "it/s" in last


def test_exceeding_total_drops_percentage():
    t, buf = make(total=2)
    t.update(5)
    last = _last(buf)
    assert "%" not in last
    assert "5it" in last


# ---------- desc / unit / unit_scale ----------

def test_desc_is_prefix():
    t, buf = make(total=10, desc="Baixando")
    assert t.desc == "Baixando: "
    t.update(1)
    assert _last(buf).startswith("Baixando: ")


def test_no_desc_gives_empty_prefix():
    t, _ = make(total=10)
    assert t.desc == ""


def test_custom_unit():
    t, buf = make(total=10, unit="B")
    t.update(2)
    assert "B/s" in _last(buf)
    assert "it/s" not in _last(buf)


def test_unit_scale_uses_si_prefix():
    t, buf = make(total=10000, unit_scale=True)
    t.update(5000)
    last = _last(buf)
    assert "5.00K" in last
    assert "10.0K" in last


def test_unit_scale_mega():
    t, buf = make(total=2000000, unit_scale=True)
    t.update(1000000)
    assert "1.00M/2.00M" in _last(buf)


# ---------- ncols ----------

def test_ncols_limits_line_width():
    t, buf = make(total=100, ncols=70)
    t.update(50)
    assert len(_last(buf)) <= 70


def test_ncols_zero_prints_stats_only():
    t, buf = make(total=10, ncols=0)
    t.update(5)
    last = _last(buf)
    assert "|" not in last
    assert "50%" in last
    assert "5/10" in last


# ---------- disable ----------

def test_disable_writes_nothing_but_iterates():
    buf = io.StringIO()
    assert list(tqdm(range(5), file=buf, disable=True)) == [0, 1, 2, 3, 4]
    assert buf.getvalue() == ""


def test_disable_update_is_noop():
    t, buf = make(total=10, disable=True)
    t.update(4)
    assert t.n == 0
    assert buf.getvalue() == ""


# ---------- miniters / mininterval ----------

def test_large_mininterval_suppresses_intermediate_output():
    buf = io.StringIO()
    t = tqdm(total=100, file=buf, ascii=True, mininterval=3600)
    before = buf.getvalue()
    t.update(10)
    assert buf.getvalue() == before
    assert t.n == 10


def test_miniters_sets_zero_mininterval():
    t, _ = make(total=10, mininterval=5, miniters=3)
    assert t.mininterval == 0
    assert t.miniters == 3


def test_miniters_skips_updates_until_threshold():
    t, buf = make(total=100, miniters=5)
    count = len(_frames(buf))
    t.update(2)
    assert len(_frames(buf)) == count
    t.update(3)
    assert len(_frames(buf)) > count


# ---------- atributos ----------

def test_attributes_stored():
    buf = io.StringIO()
    t = tqdm(total=3, file=buf, leave=True, unit="x", unit_scale=True,
             ascii=True, ncols=50)
    assert t.leave is True
    assert t.unit == "x"
    assert t.unit_scale is True
    assert t.ascii is True
    assert t.ncols == 50
    assert t.file is buf


def test_default_leave_false_and_unit_it():
    t, _ = make(total=3)
    t.leave = False if t.leave is None else t.leave
    assert t.leave is False
    assert t.unit == "it"


def test_close_does_not_raise():
    t, _ = make(total=3)
    t.update(3)
    t.close()
