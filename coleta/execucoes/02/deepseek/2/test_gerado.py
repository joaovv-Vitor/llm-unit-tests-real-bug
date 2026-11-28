import pytest
from tqdm import tqdm


# ============================================================
# Testes: total=None (sem total conhecido)
# ============================================================

class TestFormatMeterNoTotal:
    def test_basic_no_total(self):
        result = tqdm.format_meter(n=100, total=None, elapsed=1.0)
        assert 'it' in result
        assert '[' in result and ']' in result
        assert '100it' in result

    def test_no_total_with_prefix(self):
        result = tqdm.format_meter(n=50, total=None, elapsed=2.0, prefix='Processing')
        assert result.startswith('Processing: ')
        assert '50it' in result

    def test_no_total_no_prefix(self):
        result = tqdm.format_meter(n=50, total=None, elapsed=2.0)
        assert not result.startswith(':')
        assert '50it' in result

    def test_no_total_no_elapsed_no_rate(self):
        # elapsed=0 sem rate -> sem taxa, sem remaining
        result = tqdm.format_meter(n=10, total=None, elapsed=0)
        assert '10it' in result
        assert '?' in result

    def test_no_total_manual_rate(self):
        result = tqdm.format_meter(n=100, total=None, elapsed=10.0, rate=10.0)
        # rate=10it/s -> rate_noinv_fmt="10.00it/s"
        assert '10.00it/s' in result

    def test_no_total_inverse_rate(self):
        # rate muito baixo: 0.1it/s -> inv_rate = 10 s/it -> usa rate_inv_fmt
        result = tqdm.format_meter(n=1, total=None, elapsed=10.0)
        assert 's/it' in result


# ============================================================
# Testes: total definido
# ============================================================

class TestFormatMeterWithTotal:
    def test_basic_with_total(self):
        result = tqdm.format_meter(n=50, total=100, elapsed=1.0, ncols=80)
        assert '50%' in result
        assert '50/100' in result
        assert '[' in result

    def test_percentage_zero(self):
        result = tqdm.format_meter(n=0, total=100, elapsed=1.0, ncols=80)
        assert '0%' in result

    def test_percentage_full(self):
        result = tqdm.format_meter(n=100, total=100, elapsed=1.0, ncols=80)
        assert '100%' in result

    def test_percentage_rounding(self):
        # 33.333% -> arredonda para 33%
        result = tqdm.format_meter(n=1, total=3, elapsed=1.0, ncols=80)
        assert '33%' in result

    def test_n_greater_than_total_resets(self):
        # n excede total -> total vira None (sem barra de progresso)
        result = tqdm.format_meter(n=200, total=100, elapsed=1.0, ncols=80)
        assert '200it' in result
        assert '%' not in result

    def test_n_equal_total_plus_half(self):
        # limite de imprecisão float: 100.5 <= 100.5 -> total None
        result = tqdm.format_meter(n=100.5, total=100, elapsed=1.0, ncols=80)
        assert '%' not in result

    def test_n_just_below_tolerance(self):
        # 100.4 < 100.5 -> mantém total
        result = tqdm.format_meter(n=100.4, total=100, elapsed=1.0, ncols=80)
        assert '%' in result

    def test_prefix_in_output(self):
        result = tqdm.format_meter(
            n=10, total=100, elapsed=1.0, prefix='Epoch', ncols=80)
        assert 'Epoch' in result

    def test_prefix_colon_already(self):
        # prefix terminando em ": " não duplica
        result = tqdm.format_meter(
            n=10, total=100, elapsed=1.0, prefix='Epoch: ', ncols=80)
        assert 'Epoch: 10%' in result
        assert 'Epoch: : ' not in result

    def test_empty_prefix_no_colon(self):
        result = tqdm.format_meter(n=10, total=100, elapsed=1.0, ncols=80)
        assert not result.startswith(':')

    def test_postfix_string(self):
        result = tqdm.format_meter(
            n=10, total=100, elapsed=1.0, postfix='loss=0.5', ncols=80)
        assert 'loss=0.5' in result

    def test_postfix_prefixed_with_comma_space(self):
        result = tqdm.format_meter(
            n=10, total=100, elapsed=1.0, postfix='loss=0.5', ncols=80)
        assert ', loss=0.5' in result

    def test_postfix_non_string(self):
        # postfix com tipo não-string não deve falhar
        result = tqdm.format_meter(
            n=10, total=100, elapsed=1.0, postfix=42, ncols=80)
        assert '}' in result  # aparece como string dentro do r_bar

    def test_ncols_zero_no_bar(self):
        # ncols=0 -> sem barra, apenas stats
        result = tqdm.format_meter(n=50, total=100, elapsed=1.0, ncols=0)
        assert '|' not in result or result.count('|') <= 2
        # início deve ser "50%" (sem desc)
        assert result.startswith('50%')
        assert '50/100' in result


# ============================================================
# Testes: unit_scale
# ============================================================

class TestUnitScale:
    def test_unit_scale_true(self):
        result = tqdm.format_meter(
            n=1500, total=2000, elapsed=1.0, unit_scale=True, ncols=80)
        # format_sizeof: 1500 -> 1.50k
        assert 'k' in result
        assert '1.50k' in result
        assert '2.00k' in result

    def test_unit_scale_int_custom(self):
        # unit_scale != True/1 aplica escala customizada
        result = tqdm.format_meter(
            n=1, total=2, elapsed=1.0, unit_scale=1024, ncols=80)
        # n=1024, total=2048
        assert '1024' in result
        assert '2048' in result
        # unit_scale vira False, então n_fmt=str(n)
        assert 'k' not in result

    def test_unit_scale_false(self):
        result = tqdm.format_meter(
            n=1500, total=2000, elapsed=1.0, unit_scale=False, ncols=80)
        assert '1500/2000' in result


# ============================================================
# Testes: bar_format customizado
# ============================================================

class TestBarFormat:
    def test_bar_format_no_bar(self):
        bar_format = '{n_fmt}/{total_fmt}'
        result = tqdm.format_meter(
            n=3, total=10, elapsed=1.0, bar_format=bar_format)
        assert result == '3/10'

    def test_bar_format_with_percentage(self):
        bar_format = '{percentage:.0f}% done'
        result = tqdm.format_meter(
            n=50, total=100, elapsed=1.0, bar_format=bar_format)
        assert result == '50% done'

    def test_bar_format_desc_removed_when_empty(self):
        # sem prefix, "{desc}: " é removido do bar_format
        bar_format = '{desc}: {n}/{total}'
        result = tqdm.format_meter(
            n=5, total=10, elapsed=1.0, bar_format=bar_format)
        assert result == '5/10'

    def test_bar_format_desc_preserved_with_prefix(self):
        bar_format = '{desc}: {n}/{total}'
        result = tqdm.format_meter(
            n=5, total=10, elapsed=1.0, prefix='Job', bar_format=bar_format)
        assert result == 'Job: 5/10'

    def test_bar_format_no_total(self):
        # sem total, bar_format customizado com {bar} -> barra blank
        bar_format = '{n_fmt}{bar}'
        result = tqdm.format_meter(
            n=7, total=None, elapsed=1.0, bar_format=bar_format, ncols=20)
        assert result.startswith('7')

    def test_bar_format_l_r_bar(self):
        bar_format = 'L={l_bar}R={r_bar}'
        result = tqdm.format_meter(
            n=50, total=100, elapsed=1.0, bar_format=bar_format, ncols=80)
        assert 'L=' in result
        assert 'R=' in result
        assert '50/100' in result


# ============================================================
# Testes: rate / remaining
# ============================================================

class TestRateAndRemaining:
    def test_rate_computed_from_n_over_elapsed(self):
        result = tqdm.format_meter(n=100, total=200, elapsed=10.0, ncols=80)
        # rate = 10 it/s
        assert '10.00it/s' in result

    def test_manual_rate_override(self):
        result = tqdm.format_meter(
            n=100, total=200, elapsed=10.0, rate=20.0, ncols=80)
        assert '20.00it/s' in result

    def test_no_rate_when_elapsed_zero(self):
        result = tqdm.format_meter(n=10, total=100, elapsed=0, ncols=80)
        # rate ? => "?it/s"
        assert '?it/s' in result

    def test_remaining_shown_with_total_and_rate(self):
        result = tqdm.format_meter(n=50, total=100, elapsed=5.0, ncols=80)
        # rate = 10 it/s, remaining = (100-50)/10 = 5s
        assert '00:05' in result

    def test_no_remaining_without_total(self):
        result = tqdm.format_meter(n=50, total=None, elapsed=5.0)
        assert '?' in result


# ============================================================
# Testes: unit
# ============================================================

class TestUnit:
    def test_custom_unit(self):
        result = tqdm.format_meter(
            n=5, total=10, elapsed=1.0, unit='files', ncols=80)
        assert '5/10' in result
        # unidade aparece na rate_fmt
        assert 'files' in result

    def test_default_unit_it(self):
        result = tqdm.format_meter(n=5, total=None, elapsed=1.0)
        assert 'it' in result


# ============================================================
# Testes: ascii
# ============================================================

class TestAscii:
    def test_ascii_bar(self):
        result = tqdm.format_meter(
            n=50, total=100, elapsed=1.0, ascii=True, ncols=80)
        assert '%' in result
        assert '50/100' in result

    def test_unicode_bar(self):
        result = tqdm.format_meter(
            n=50, total=100, elapsed=1.0, ascii=False, ncols=80)
        assert '%' in result


# ============================================================
# Testes: ncols
# ============================================================

class TestNcols:
    def test_ncols_respects_width(self):
        result = tqdm.format_meter(
            n=50, total=100, elapsed=1.0, ncols=40)
        # O comprimento visual deve ser <= ncols
        assert len(result) <= 40

    def test_ncols_zero_returns_stats(self):
        result = tqdm.format_meter(n=50, total=100, elapsed=1.0, ncols=0)
        assert result.startswith('50%')
        assert '50/100' in result


# ============================================================
# Testes: combinações
# ============================================================

class TestCombinations:
    def test_full_combo(self):
        result = tqdm.format_meter(
            n=250, total=500, elapsed=12.5,
            prefix='Download', postfix='err=0.01',
            unit='B', unit_scale=True, ncols=100)
        assert 'Download' in result
        assert '50%' in result
        assert 'err=0.01' in result

    def test_total_none_with_prefix_and_postfix(self):
        result = tqdm.format_meter(
            n=42, total=None, elapsed=3.0,
            prefix='Wait', postfix='ok')
        assert 'Wait' in result
        assert '42it' in result
        assert 'ok' in result

    def test_float_n_and_total(self):
        result = tqdm.format_meter(
            n=0.5, total=1.0, elapsed=0.5, ncols=80)
        assert '50%' in result
