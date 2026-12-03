"""Classical parts of Shor's algorithm.

These functions mirror the classical post-processing in ``qsharp/src/Shor.qs``
(continued fractions, period checks and the gcd step), so that results from the
quantum simulator can be analysed and tested in Python.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import gcd
from typing import Final

MODULUS: Final[int] = 15
"""The number being factored."""

COUNTING_QUBITS: Final[int] = 8
"""Size of the phase-estimation register; must match ``CountingQubits()`` in Shor.qs."""

COPRIME_BASES: Final[tuple[int, ...]] = (2, 4, 7, 8, 11, 13, 14)
"""Bases 1 < a < 15 with gcd(a, 15) = 1; must match ``CoprimeBases()`` in Shor.qs."""


@dataclass(frozen=True)
class Outcome:
    """What one phase-estimation measurement tells us."""

    measurement: int
    period_guess: int
    factors: tuple[int, int] | None

    @property
    def succeeded(self) -> bool:
        """True if this measurement led directly to non-trivial factors."""
        return self.factors is not None


def multiplicative_order(a: int, n: int) -> int:
    """Return the smallest r > 0 with a**r ≡ 1 (mod n), by brute force.

    This is the quantity Shor's algorithm finds efficiently. Brute force is only
    feasible for tiny n, which is the point.
    """
    if n < 2:
        raise ValueError(f"n must be at least 2, got {n}")
    if gcd(a, n) != 1:
        raise ValueError(f"a = {a} is not coprime to n = {n}")
    r = 1
    while pow(a, r, n) != 1:
        r += 1
    return r


def period_from_phase(measurement: int, bits: int, max_period: int) -> int:
    """Guess the period r from a phase measurement m, where m / 2**bits ≈ s / r.

    Walks the continued-fraction convergents of m / 2**bits and returns the
    denominator of the last one whose denominator does not exceed ``max_period``.
    Matches ``PeriodFromPhase`` in Shor.qs.
    """
    if bits < 1:
        raise ValueError(f"bits must be positive, got {bits}")
    if not 0 <= measurement < 2**bits:
        raise ValueError(f"measurement must be in [0, {2**bits}), got {measurement}")
    if max_period < 1:
        raise ValueError(f"max_period must be positive, got {max_period}")

    h_prev, h = 0, 1
    k_prev, k = 1, 0
    num, den = measurement, 2**bits
    best = 1
    while den != 0:
        quotient = num // den
        num, den = den, num - quotient * den
        h_next, k_next = quotient * h + h_prev, quotient * k + k_prev
        if k_next > max_period:
            break
        h_prev, h = h, h_next
        k_prev, k = k, k_next
        best = k_next
    return best


def factors_from_period(a: int, r: int, n: int) -> tuple[int, int] | None:
    """Return non-trivial factors (p, q) of n from a period guess r, or None.

    Fails (returns None) if r is not actually a period of a, if r is odd, if
    a**(r/2) ≡ -1 (mod n), or if the gcds are trivial.
    """
    if r < 1:
        raise ValueError(f"r must be positive, got {r}")
    if pow(a, r, n) != 1 or r % 2 == 1:
        return None
    half = pow(a, r // 2, n)
    if half == n - 1:
        return None
    p, q = gcd(half - 1, n), gcd(half + 1, n)
    if p in (1, n) or q in (1, n):
        return None
    return (min(p, q), max(p, q))


def analyse_measurement(
    a: int,
    measurement: int,
    *,
    n: int = MODULUS,
    bits: int = COUNTING_QUBITS,
) -> Outcome:
    """Run the full classical post-processing on one phase-estimation measurement."""
    r = period_from_phase(measurement, bits, n)
    return Outcome(measurement=measurement, period_guess=r, factors=factors_from_period(a, r, n))


def expected_measurements(a: int, *, n: int = MODULUS, bits: int = COUNTING_QUBITS) -> set[int]:
    """Measurements an ideal simulator can return when r divides 2**bits.

    The peaks sit exactly at multiples of 2**bits / r.
    """
    r = multiplicative_order(a, n)
    size = 2**bits
    if size % r != 0:
        raise ValueError(f"period {r} does not divide {size}; peaks are not exact")
    return set(range(0, size, size // r))
