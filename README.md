# quantum-factoring

> **Archived.** This was a first, textbook exercise (Shor's algorithm factoring 15). My current quantum work is in **[quantum-reality-checks](https://github.com/ctsquire/quantum-reality-checks)**, which asks whether quantum computers actually beat classical ones for real data jobs, and when.

[![CI](https://github.com/ctsquire/quantum-factoring/actions/workflows/ci.yml/badge.svg)](https://github.com/ctsquire/quantum-factoring/actions/workflows/ci.yml)
![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue)
![Q#](https://img.shields.io/badge/Q%23-QDK%201.x-purple)
![mypy strict](https://img.shields.io/badge/mypy-strict-success)
![Licence: MIT](https://img.shields.io/badge/licence-MIT-green)

**Shor's algorithm in Q#: factoring 15 on a simulated quantum computer, and why the internet is moving to post-quantum cryptography.**

```
Attempt 1: a = 7, measured 192/256, period guess r = 4
  gcd(4 − 1, 15) = 3, gcd(4 + 1, 15) = 5
15 = 3 × 5
```

## Why this, why now

On 2 December 2026, Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle published a [joint statement](https://www.anthropic.com/news/joint-statement-post-quantum-cryptography) backing US government guidance to move to NIST's post-quantum cryptography standards as soon as possible. On the same day, the NSA, CISA and the White House Office of the National Cyber Director issued their own statement urging organisations to speed up the move.

The reason is Shor's algorithm. RSA and elliptic-curve cryptography are safe only because factoring large numbers (and the related discrete-log problem) is infeasible for classical computers. Shor showed in 1994 that a large enough quantum computer can solve both efficiently. This repo builds that algorithm from scratch in Q# so you can see exactly where the quantum speed-up comes from.

## How it works

Factoring N reduces to **period finding**. Pick a number `a` that shares no factor with N, and find the smallest `r > 0` with `aʳ ≡ 1 (mod N)`. If `r` is even, `gcd(a^(r/2) ± 1, N)` usually gives the factors.

| Step | Classical or quantum | Where in the code |
|---|---|---|
| Pick a base `a` coprime to N | Classical | `Main` |
| Find the period `r` of `aˣ mod N` | **Quantum** (phase estimation) | `EstimatePhase` |
| Turn the measured phase into `r` | Classical (continued fractions) | `PeriodFromPhase` |
| Compute `gcd(a^(r/2) ± 1, N)` | Classical | `Main` |

**The quantum step.** The operator `U|y⟩ = |a·y mod N⟩` has eigenvalues `e^(2πi·s/r)`. Quantum phase estimation puts an 8-qubit counting register into superposition, applies `U^(2ʲ)` controlled on counting qubit `j`, and runs an inverse quantum Fourier transform. Measuring then gives `m` with `m / 256 ≈ s / r`. Interference across the superposition reveals the period without computing `aˣ` one value at a time. That is the part no known classical algorithm can do efficiently for large N.

**A shortcut that only works for N = 15.** Multiplying by 2, 4 or 8 mod 15 just rotates the bits of a 4-bit number. Multiplying by `15 − k` is the same as multiplying by `k` and then flipping every bit. So `MultiplyModFifteen` in [`Shor.qs`](quantum_factoring/qsharp/src/Shor.qs) needs only SWAP and X gates rather than a full reversible arithmetic circuit. Factoring a general N needs real modular arithmetic. That is most of the engineering in a full-scale implementation, and it is the next thing to add here.

## Project layout

```
quantum_factoring/
├── qsharp/
│   ├── qsharp.json         Q# project manifest
│   └── src/
│       ├── Shor.qs         the algorithm: phase estimation, QFT, modular multiplier
│       └── Tests.qs        Q# tests for each quantum operation
├── classical.py            typed Python version of the classical steps
└── experiment.py           command-line interface around the Q# simulator
tests/
├── test_classical.py       unit tests for the classical maths
├── test_experiment.py      CLI tests with the simulator stubbed out
└── test_qsharp.py          runs the Q# tests and checks Q# results against Python
```

## Running it

Needs Python 3.10+ and the [Azure Quantum Development Kit](https://learn.microsoft.com/azure/quantum/install-overview-qdk) (QDK 1.x), which `pip` installs as the `qsharp` package.

```bash
pip install -e ".[dev]"
python -m quantum_factoring factor                              # run Shor's algorithm once
python -m quantum_factoring experiment --base 7 --shots 500     # histogram of the quantum step
```

**In VS Code.** Install the *Azure Quantum Development Kit* extension, open `quantum_factoring/qsharp/src/Shor.qs`, and click **Run** above `Main`. The attempts and factors appear in the debug console.

## Tests and checks

```bash
pytest          # unit tests, plus the Q# tests on the simulator
mypy            # strict type checking
ruff check .    # linting
```

The Q# tests check each quantum building block on the simulator:

- **The multiplier:** gives `b·y mod 15` for every base and input.
- **The controlled multiplier:** acts only when its control qubit is on.
- **The adjoint multiplier:** undoes the multiplier.
- **The QFT:** matches its mathematical definition.
- **Phase estimation:** only returns multiples of `256 / r`.

The Python tests:

- check that the Q# continued-fraction code agrees with the Python version for all 256 possible measurements
- check that the measurement distribution has the expected peaks
- run the full algorithm end to end

## CI/CD

GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) runs on every push and pull request:

1. **Lint and type-check:** `ruff` (lint and format) and `mypy --strict`.
2. **Tests:** the full suite, including the Q# simulator tests, on Python 3.10, 3.12 and 3.13. The job fails if any test is skipped, so the Q# tests can't silently drop out.
3. **Build:** builds the wheel, checks that it contains the Q# sources, installs it in a clean environment and runs it.

Pushing a version tag (`v0.1.0`) triggers [`release.yml`](.github/workflows/release.yml). It reruns the whole pipeline and publishes a GitHub Release with the built package. Dependabot keeps the Actions and Python dependencies up to date.

## What to expect

For N = 15 the periods divide 256 exactly, so the measurements fall only on multiples of `256 / r`:

| Base `a` | Period `r` | Possible measurements `m` | Chance one attempt gives 3 × 5 |
|---|---|---|---|
| 2, 7, 8, 13 | 4 | 0, 64, 128, 192 (25% each) | 50% |
| 4, 11 | 2 | 0, 128 (50% each) | 50% |
| 14 | 2 | 0, 128 (50% each) | 0% (14 ≡ −1, so the factors are trivial) |

A measurement of 0 tells you nothing. For `r = 4`, a measurement of 128 reduces to `1/2` and suggests the wrong period. Both cases are expected, and the program simply retries. On average Shor's algorithm needs only a few attempts.

## Why this doesn't break RSA (yet)

Factoring 15 needs 12 qubits on a simulator. Breaking a 2048-bit RSA key is a different scale. The best published estimate, [Gidney (2025)](https://arxiv.org/abs/2505.15917), is under a million noisy physical qubits running for under a week. That is far beyond today's hardware, but down from 20 million qubits in the [2019 estimate](https://arxiv.org/abs/1905.09749).

The urgency comes from **"harvest now, decrypt later"**: encrypted traffic recorded today can be decrypted once such a machine exists. Data that must stay secret for years needs protecting now.

## What replaces RSA

NIST finalised its first post-quantum standards in August 2024:

- **ML-KEM** ([FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)) for key exchange, replacing RSA and ECDH key exchange.
- **ML-DSA** ([FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)) and **SLH-DSA** ([FIPS 205](https://csrc.nist.gov/pubs/fips/205/final)) for digital signatures.

These are based on lattice and hash problems that Shor's algorithm doesn't apply to. Many deployments run them in **hybrid** mode alongside classical algorithms during the transition. Symmetric ciphers like AES are only weakened (by Grover's algorithm), and longer keys fix that.

## Next steps

- [ ] Replace the N = 15 shortcut with general modular multiplication, so any small N can be factored.
- [ ] Use the QDK resource estimator to estimate the qubits and runtime needed for larger N.
- [ ] Add a Grover's search example to show the effect on symmetric keys.

## Licence

MIT
