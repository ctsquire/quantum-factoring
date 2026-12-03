"""Tests that run the Q# code on the QDK simulator.

Skipped automatically when the ``qsharp`` package is not installed; CI always installs it.
"""

from __future__ import annotations

from typing import Any

import pytest

from quantum_factoring.classical import (
    COPRIME_BASES,
    COUNTING_QUBITS,
    MODULUS,
    expected_measurements,
    period_from_phase,
)
from quantum_factoring.experiment import QSHARP_PROJECT, estimate_phases, factor

qsharp: Any = pytest.importorskip("qsharp")

pytestmark = pytest.mark.quantum

QSHARP_TESTS = [
    "MultiplierIsCorrect",
    "ControlledMultiplierRespectsControl",
    "MultiplierAdjointIsInverse",
    "QftMatchesDefinition",
    "QftAdjointIsInverse",
    "PhaseEstimationOnlyReturnsMultiplesOfPeriodStep",
    "PeriodFromPhaseRecoversExactPeriods",
]


@pytest.fixture(autouse=True)
def _qsharp_project() -> None:
    qsharp.init(project_root=str(QSHARP_PROJECT))


@pytest.mark.parametrize("name", QSHARP_TESTS)
def test_qsharp_unit_test(name: str) -> None:
    """Each Q# test operation fails with an error if any of its checks fail."""
    qsharp.eval(f"QuantumFactoring.Tests.{name}()")


def test_every_qsharp_test_is_listed() -> None:
    source = (QSHARP_PROJECT / "src" / "Tests.qs").read_text(encoding="utf-8")
    declared = {
        line.split()[1].split("(")[0]
        for line in source.splitlines()
        if line.strip().startswith(("operation ", "function "))
        and "()" in line
        and ": Unit" in line
    }
    assert declared == set(QSHARP_TESTS)


def test_qsharp_constants_match_python() -> None:
    assert qsharp.eval("QuantumFactoring.Modulus()") == MODULUS
    assert qsharp.eval("QuantumFactoring.CountingQubits()") == COUNTING_QUBITS
    assert tuple(qsharp.eval("QuantumFactoring.CoprimeBases()")) == COPRIME_BASES


def test_qsharp_period_from_phase_matches_python_for_every_measurement() -> None:
    for m in range(2**COUNTING_QUBITS):
        qsharp_value = qsharp.eval(
            f"QuantumFactoring.PeriodFromPhase({m}, {COUNTING_QUBITS}, {MODULUS})"
        )
        assert qsharp_value == period_from_phase(m, COUNTING_QUBITS, MODULUS), m


@pytest.mark.parametrize("a", COPRIME_BASES)
def test_phase_estimation_distribution(a: int) -> None:
    shots = 400
    measurements = estimate_phases(a, shots)
    expected = expected_measurements(a)
    assert set(measurements) <= expected
    # Each ideal peak is equally likely (probability 1/r); allow generous sampling noise.
    for peak in expected:
        share = measurements.count(peak) / shots
        assert abs(share - 1 / len(expected)) < 0.1, (a, peak, share)


def test_main_factors_15() -> None:
    for _ in range(5):
        assert sorted(factor()) == [3, 5]
