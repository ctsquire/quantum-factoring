# quantum-factoring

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

**A shortcut that only works for N = 15.** Multiplying by 2, 4 or 8 mod 15 just rotates the bits of a 4-bit number. Multiplying by `15 − k` is the same as multiplying by `k` and then flipping every bit. So `MultiplyModFifteen` needs only SWAP and X gates rather than a full reversible arithmetic circuit. Factoring a general N needs real modular arithmetic. That is most of the engineering in a full-scale implementation, and it is the next thing to add here.

## Running it

You need the [Azure Quantum Development Kit](https://learn.microsoft.com/azure/quantum/install-overview-qdk) (QDK 1.x).

**In VS Code.** Install the *Azure Quantum Development Kit* extension, open this folder, open `src/Shor.qs`, and click **Run** above `Main`. The attempts and factors appear in the debug console.

**From Python.**

```bash
pip install qsharp
python run_experiment.py            # base a = 7, 500 shots
python run_experiment.py 2 1000     # base a = 2, 1000 shots
```

`run_experiment.py` runs only the quantum step many times, prints a histogram of measured phases, and shows which measurements lead to the factors.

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
