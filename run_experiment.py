"""Run the quantum step of Shor's algorithm many times and look at the results.

Runs QuantumFactoring.EstimatePhase on the QDK simulator, prints a histogram of
the measured phases, then shows which measurements lead to the factors of 15.

Usage:
    pip install qsharp
    python run_experiment.py            # base a = 7, 500 shots
    python run_experiment.py 2 1000     # base a = 2, 1000 shots
"""

import sys
from collections import Counter
from fractions import Fraction
from math import gcd
from pathlib import Path

import qsharp

N = 15
COUNTING_QUBITS = 8  # must match CountingQubits() in src/Shor.qs


def factors_from_measurement(a: int, m: int):
    """Classical post-processing: phase -> period guess -> factors (or None)."""
    phase = Fraction(m, 2**COUNTING_QUBITS)
    r = phase.limit_denominator(N).denominator
    if pow(a, r, N) != 1 or r % 2 == 1:
        return r, None
    half = pow(a, r // 2, N)
    if half == N - 1:
        return r, None
    p, q = gcd(half - 1, N), gcd(half + 1, N)
    if 1 in (p, q) or N in (p, q):
        return r, None
    return r, (p, q)


def main() -> None:
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    shots = int(sys.argv[2]) if len(sys.argv) > 2 else 500
    if not 1 < a < N or gcd(a, N) != 1:
        raise SystemExit(f"Base must be coprime to {N}: one of 2, 4, 7, 8, 11, 13, 14.")

    qsharp.init(project_root=str(Path(__file__).resolve().parent))
    results = qsharp.run(f"QuantumFactoring.EstimatePhase({a})", shots=shots)
    counts = Counter(int(m) for m in results)

    print(f"Phase estimation for a = {a}, N = {N}, {shots} shots\n")
    print(f"{'m':>5} {'phase':>8} {'count':>6}  histogram")
    for m in sorted(counts):
        bar = "#" * round(50 * counts[m] / shots)
        print(f"{m:>5} {str(Fraction(m, 2**COUNTING_QUBITS)):>8} {counts[m]:>6}  {bar}")

    print("\nClassical post-processing:")
    successes = 0
    for m in sorted(counts):
        r, f = factors_from_measurement(a, m)
        outcome = f"{N} = {f[0]} x {f[1]}" if f else "no factors (retry)"
        print(f"  m = {m:>3} -> period guess r = {r:>2} -> {outcome}")
        if f:
            successes += counts[m]

    print(f"\n{successes}/{shots} shots ({successes / shots:.0%}) led directly to the factors.")


if __name__ == "__main__":
    main()
