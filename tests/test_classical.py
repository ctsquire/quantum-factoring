"""Unit tests for the classical post-processing (no quantum simulator needed)."""

from __future__ import annotations

from fractions import Fraction
from math import gcd

import pytest

from quantum_factoring.classical import (
    COPRIME_BASES,
    COUNTING_QUBITS,
    MODULUS,
    analyse_measurement,
    expected_measurements,
    factors_from_period,
    multiplicative_order,
    period_from_phase,
)

KNOWN_ORDERS = {2: 4, 4: 2, 7: 4, 8: 4, 11: 2, 13: 4, 14: 2}


def test_coprime_bases_are_exactly_the_units_mod_15() -> None:
    assert set(COPRIME_BASES) == {a for a in range(2, MODULUS) if gcd(a, MODULUS) == 1}


@pytest.mark.parametrize(("a", "order"), KNOWN_ORDERS.items())
def test_multiplicative_order(a: int, order: int) -> None:
    assert multiplicative_order(a, MODULUS) == order


def test_multiplicative_order_rejects_non_coprime_base() -> None:
    with pytest.raises(ValueError, match="not coprime"):
        multiplicative_order(5, MODULUS)


@pytest.mark.parametrize(
    ("measurement", "period"),
    [(0, 1), (64, 4), (128, 2), (192, 4)],
)
def test_period_from_phase_on_ideal_peaks(measurement: int, period: int) -> None:
    assert period_from_phase(measurement, COUNTING_QUBITS, MODULUS) == period


@pytest.mark.parametrize("r", range(1, 16))
@pytest.mark.parametrize("bits", [8, 10, 12])
def test_period_from_phase_recovers_reduced_denominator(r: int, bits: int) -> None:
    """For a phase close to s/r, the guess is r / gcd(s, r): continued fractions only see
    the reduced fraction, which is why Shor's algorithm sometimes has to retry."""
    size = 2**bits
    for s in range(r):
        measurement = round(size * s / r) % size
        guess = period_from_phase(measurement, bits, MODULUS)
        assert guess == r // gcd(s, r), (s, r, measurement, guess)


@pytest.mark.parametrize("measurement", range(2**COUNTING_QUBITS))
def test_period_guess_is_a_continued_fraction_denominator(measurement: int) -> None:
    """The guess should be close: |m/256 - s/r| < 1/(r * 15) for some s."""
    size = 2**COUNTING_QUBITS
    r = period_from_phase(measurement, COUNTING_QUBITS, MODULUS)
    assert 1 <= r <= MODULUS
    closest = Fraction(round(Fraction(measurement, size) * r), r)
    assert abs(Fraction(measurement, size) - closest) <= Fraction(1, r * MODULUS) or r == 1


@pytest.mark.parametrize(
    ("measurement", "bits", "max_period", "message"),
    [
        (-1, 8, 15, "measurement"),
        (256, 8, 15, "measurement"),
        (0, 0, 15, "bits"),
        (0, 8, 0, "max_period"),
    ],
)
def test_period_from_phase_rejects_bad_input(
    measurement: int, bits: int, max_period: int, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        period_from_phase(measurement, bits, max_period)


@pytest.mark.parametrize("a", [2, 4, 7, 8, 11, 13])
def test_factors_from_true_period(a: int) -> None:
    assert factors_from_period(a, KNOWN_ORDERS[a], MODULUS) == (3, 5)


def test_factors_from_period_fails_when_a_is_minus_one() -> None:
    # 14 ≡ -1 (mod 15), so a^(r/2) ≡ -1 and the gcds are trivial.
    assert factors_from_period(14, 2, MODULUS) is None


@pytest.mark.parametrize(("a", "r"), [(7, 2), (7, 3), (2, 1)])
def test_factors_from_period_fails_for_wrong_period(a: int, r: int) -> None:
    assert factors_from_period(a, r, MODULUS) is None


def test_factors_from_period_fails_for_multiple_of_period() -> None:
    # 2^8 ≡ 1 but 2^4 ≡ 1 too, so gcd(2^4 - 1, 15) = 15: trivial.
    assert factors_from_period(2, 8, MODULUS) is None


@pytest.mark.parametrize("a", COPRIME_BASES)
def test_expected_measurements_are_multiples_of_256_over_r(a: int) -> None:
    r = KNOWN_ORDERS[a]
    assert expected_measurements(a) == {k * 256 // r for k in range(r)}


@pytest.mark.parametrize("a", COPRIME_BASES)
def test_half_of_ideal_measurements_succeed_except_minus_one(a: int) -> None:
    outcomes = [analyse_measurement(a, m) for m in expected_measurements(a)]
    successes = sum(o.succeeded for o in outcomes)
    if a == 14:
        assert successes == 0
    else:
        assert successes == len(outcomes) // 2
        assert all(o.factors == (3, 5) for o in outcomes if o.succeeded)
