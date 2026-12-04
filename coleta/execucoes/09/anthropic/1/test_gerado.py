import io

import pytest
from tqdm import tqdm


def last_msg(buf):
    """Última mensagem escrita (separada por '\\r'), sem espaços finais."""
    parts = [p for p in buf.getvalue().split('\r') if p.strip()]
    return parts[-1].strip() if parts else ''


def make(buf=None, **kw):
    buf = buf if buf is not None else io.StringIO()
    kw.setdefault('ascii', True)
    return buf, tqdm(file=buf, **kw)


def test_iteration_yields_same_items():
    buf = io.StringIO()
    data = list(range(20))
    out = [x for x in tqdm(data, file=buf, ascii=True)]
    assert out == data


def test_iteration_over_generator():
    buf = io.StringIO()
    out = list(tqdm((i * 2 for i in range(5)), file=buf, ascii=True))
    assert out == [0, 2, 4, 6, 8]


def test_len_delegates_to_iterable():
    buf = io.StringIO()
    t = tqdm(range(7), file=buf, ascii=True)
    assert len(t) == 7


def test_total_inferred_from_len():
    buf, t = make(iterable=range(10))
    assert t.total == 10
    assert '0/10' in buf.getvalue()
    assert '0%' in buf.getvalue()


def test_total_none_for_generator():
    buf, t = make(iterable=(i for i in range(3)))
    assert t.total is None
    assert '%' not in buf.getvalue()
    assert '0it [' in buf.getvalue()


def test_explicit_total_overrides_len():
    buf, t = make(iterable=range(10), total=50)
    assert t.total == 50
    assert '0/50' in buf.getvalue()


def test_initial_counter_is_zero():
    _, t = make(total=10)
    assert t.n == 0


def test_update_increments_counter():
    _, t = make(total=100, miniters=1)
    t.update()
    t.update(4)
    assert t.n == 5


def test_update_nonpositive_counts_as_one():
    _, t = make(total=100, miniters=1)
    t.update(0)
    assert t.n == 1
    t.update(-5)
    assert t.n == 2


def test_update_prints_progress():
    buf, t = make(total=10, miniters=1)
    t.update(3)
    assert '3/10' in last_msg(buf)
    assert ' 30%' in last_msg(buf)


def test_ascii_bar_half():
    buf, t = make(total=10, miniters=1)
    t.update(5)
    msg = last_msg(buf)
    assert ' 50%|#####' in msg
    assert '5/10' in msg


def test_full_bar_at_100_percent():
    buf, t = make(total=10, miniters=1)
    t.update(10)
    msg = last_msg(buf)
    assert '100%' in msg
    assert '#' * 10 in msg


def test_n_above_total_drops_percentage():
    buf, t = make(total=10, miniters=1)
    t.update(15)
    msg = last_msg(buf)
    assert '%' not in msg
    assert '15it [' in msg


def test_desc_prefix():
    buf, t = make(total=10, desc='Loading', miniters=1)
    assert t.desc == 'Loading: '
    t.update(1)
    assert last_msg(buf).startswith('Loading: ')


def test_no_desc_gives_empty_prefix():
    _, t = make(total=10)
    assert t.desc == ''


def test_custom_unit_without_total():
    buf, t = make(unit='img', miniters=1)
    t.update(4)
    msg = last_msg(buf)
    assert '4img' in msg
    assert 'img/s' in msg


def test_unit_scale():
    buf, t = make(total=10000, unit_scale=True, miniters=1)
    t.update(1500)
    msg = last_msg(buf)
    assert '1.50K/10.0K' in msg


def test_ncols_limits_width():
    buf, t = make(total=100, ncols=60, miniters=1)
    t.update(50)
    assert len(last_msg(buf)) <= 60


def test_ncols_zero_prints_only_stats():
    buf, t = make(total=10, ncols=0, miniters=1)
    t.update(5)
    msg = last_msg(buf)
    assert '|' not in msg
    assert '5/10' in msg
    assert '50%' in msg


def test_disable_produces_no_output():
    buf = io.StringIO()
    t = tqdm(total=10, file=buf, disable=True, ascii=True)
    t.update(5)
    assert buf.getvalue() == ''


def test_disable_still_iterates():
    buf = io.StringIO()
    out = list(tqdm(range(5), file=buf, disable=True, ascii=True))
    assert out == [0, 1, 2, 3, 4]
    assert buf.getvalue() == ''


def test_disable_update_does_not_count():
    buf = io.StringIO()
    t = tqdm(total=10, file=buf, disable=True, ascii=True)
    t.update(3)
    assert t.n == 0


def test_mininterval_suppresses_rapid_updates():
    buf, t = make(total=1000, mininterval=3600)
    before = buf.getvalue()
    for _ in range(10):
        t.update()
    assert buf.getvalue() == before
    assert t.n == 10


def test_miniters_forces_every_update_print():
    buf, t = make(total=10, miniters=1)
    for i in range(1, 4):
        t.update()
        assert '{0}/10'.format(i) in last_msg(buf)


def test_iteration_reaches_completion_output():
    buf = io.StringIO()
    for _ in tqdm(range(5), file=buf, ascii=True, miniters=1):
        pass
    assert '5/5' in buf.getvalue()


def test_stores_parameters():
    buf, t = make(total=5, leave=True, unit='x', unit_scale=True,
                  mininterval=0.5, ncols=40)
    assert t.total == 5
    assert t.leave is True
    assert t.unit == 'x'
    assert t.unit_scale is True
    assert t.ncols == 40
    assert t.mininterval == 0.5
    assert t.file is buf


def test_miniters_given_sets_mininterval_zero():
    _, t = make(total=5, mininterval=5, miniters=2)
    assert t.mininterval == 0
    assert t.miniters == 2
