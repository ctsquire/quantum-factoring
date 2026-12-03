"""Run Shor's algorithm on the QDK simulator from the command line.

Examples::

    python -m quantum_factoring factor
    python -m quantum_factoring experiment --base 7 --shots 500
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Final

from quantum_factoring.classical import (
    COPRIME_BASES,
    COUNTING_QUBITS,
    MODULUS,
    Outcome,
    analyse_measurement,
)

QSHARP_PROJECT: Final[Path] = Path(__file__).resolve().parent / "qsharp"
"""Folder containing qsharp.json and the Q# sources."""

HISTOGRAM_WIDTH: Final[int] = 50


@dataclass(frozen=True)
class ExperimentSummary:
    """Results of running phase estimation many times for one base."""

    base: int
    shots: int
    counts: dict[int, int]
    outcomes: list[Outcome]

    @property
    def successful_shots(self) -> int:
        """Number of shots whose measurement led directly to the factors."""
        return sum(self.counts[o.measurement] for o in self.outcomes if o.succeeded)


def _init_qsharp() -> None:
    # Imported lazily so the classical code and its tests run without the QDK installed.
    import qsharp

    qsharp.init(project_root=str(QSHARP_PROJECT))


def _as_ints(values: object) -> list[int]:
    if not isinstance(values, list):
        raise TypeError(f"Expected a list of results, got {type(values).__name__}")
    ints: list[int] = []
    for value in values:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"Expected an integer result, got {value!r}")
        ints.append(value)
    return ints


def estimate_phases(base: int, shots: int) -> list[int]:
    """Run QuantumFactoring.EstimatePhase(base) ``shots`` times and return the measurements."""
    if base not in COPRIME_BASES:
        raise ValueError(f"base must be one of {COPRIME_BASES}, got {base}")
    if shots < 1:
        raise ValueError(f"shots must be positive, got {shots}")
    _init_qsharp()
    import qsharp

    return _as_ints(qsharp.run(f"QuantumFactoring.EstimatePhase({base})", shots=shots))


def factor() -> tuple[int, int]:
    """Run the full algorithm (QuantumFactoring.Main) once and return the factors of 15."""
    _init_qsharp()
    import qsharp

    results = qsharp.run("QuantumFactoring.Main()", shots=1)
    if not isinstance(results, list) or len(results) != 1:
        raise TypeError(f"Expected one result, got {results!r}")
    p, q = _as_ints(list(results[0]))
    return (p, q)


def summarise(base: int, measurements: Sequence[int]) -> ExperimentSummary:
    """Count the measurements and run classical post-processing on each distinct value."""
    counts = dict(sorted(Counter(measurements).items()))
    outcomes = [analyse_measurement(base, m) for m in counts]
    return ExperimentSummary(base=base, shots=len(measurements), counts=counts, outcomes=outcomes)


def format_report(summary: ExperimentSummary) -> str:
    """Render an experiment summary as a plain-text report with a histogram."""
    size = 2**COUNTING_QUBITS
    lines = [
        f"Phase estimation for a = {summary.base}, N = {MODULUS}, {summary.shots} shots",
        "",
        f"{'m':>5} {'phase':>8} {'count':>6}  histogram",
    ]
    for m, count in summary.counts.items():
        bar = "#" * round(HISTOGRAM_WIDTH * count / summary.shots)
        lines.append(f"{m:>5} {Fraction(m, size)!s:>8} {count:>6}  {bar}")

    lines += ["", "Classical post-processing:"]
    for outcome in summary.outcomes:
        result = (
            f"{MODULUS} = {outcome.factors[0]} x {outcome.factors[1]}"
            if outcome.factors
            else "no factors (retry)"
        )
        lines.append(
            f"  m = {outcome.measurement:>3} -> "
            f"period guess r = {outcome.period_guess:>2} -> {result}"
        )

    share = summary.successful_shots / summary.shots
    lines += [
        "",
        f"{summary.successful_shots}/{summary.shots} shots ({share:.0%}) "
        "led directly to the factors.",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        prog="quantum-factoring", description="Shor's algorithm for N = 15 in Q#."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("factor", help="run the full algorithm once and print the factors")

    experiment = commands.add_parser(
        "experiment", help="run the quantum step many times and show the histogram"
    )
    experiment.add_argument("--base", type=int, default=7, choices=COPRIME_BASES)
    experiment.add_argument("--shots", type=int, default=500)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for ``python -m quantum_factoring``."""
    args = build_parser().parse_args(argv)
    if args.command == "factor":
        p, q = factor()
        print(f"{MODULUS} = {p} x {q}")
    else:
        base: int = args.base
        shots: int = args.shots
        print(format_report(summarise(base, estimate_phases(base, shots))))
    return 0
