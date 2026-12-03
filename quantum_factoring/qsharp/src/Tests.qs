/// # Tests for the quantum operations in Shor.qs
///
/// Each test is a parameterless operation that fails (through `Fact`) if a check fails.
/// They are run by `tests/test_qsharp.py` (see `QSHARP_TESTS` there), and can also be
/// run one at a time from VS Code.
namespace QuantumFactoring.Tests {
    import Std.Convert.*;
    import Std.Diagnostics.*;
    import Std.Math.*;
    import Std.Measurement.*;
    import QuantumFactoring.*;

    /// Writes `value` into a little-endian register that starts in |0…0⟩.
    operation PrepareInteger(value : Int, register : Qubit[]) : Unit is Adj + Ctl {
        for i in 0..Length(register) - 1 {
            if ((value >>> i) &&& 1) == 1 {
                X(register[i]);
            }
        }
    }

    /// The smallest r > 0 with a^r ≡ 1 (mod n), by brute force (reference for the tests).
    function MultiplicativeOrder(a : Int, n : Int) : Int {
        mutable r = 1;
        while ExpModI(a, r, n) != 1 {
            set r += 1;
        }
        return r;
    }

    /// |y⟩ ↦ |b·y mod 15⟩ for every coprime b (and b = 1) and every y in 1..14.
    operation MultiplierIsCorrect() : Unit {
        for b in [1] + CoprimeBases() {
            for y in 1..14 {
                use register = Qubit[4];
                PrepareInteger(y, register);
                MultiplyModFifteen(b, register);
                let result = ResultArrayAsInt(MResetEachZ(register));
                Fact(result == (b * y) % 15, $"{b} × {y} mod 15 gave {result}, expected {(b * y) % 15}.");
            }
        }
    }

    /// The controlled multiplier acts only when the control qubit is |1⟩.
    operation ControlledMultiplierRespectsControl() : Unit {
        for b in CoprimeBases() {
            for y in 1..14 {
                for controlOn in [false, true] {
                    use control = Qubit();
                    use register = Qubit[4];
                    if controlOn {
                        X(control);
                    }
                    PrepareInteger(y, register);
                    Controlled MultiplyModFifteen([control], (b, register));
                    let result = ResultArrayAsInt(MResetEachZ(register));
                    let expected = controlOn ? (b * y) % 15 | y;
                    Fact(result == expected, $"Controlled multiply by {b} on {y} (control {controlOn}) gave {result}, expected {expected}.");
                    Reset(control);
                }
            }
        }
    }

    /// Adjoint MultiplyModFifteen undoes MultiplyModFifteen.
    operation MultiplierAdjointIsInverse() : Unit {
        for b in CoprimeBases() {
            for y in 1..14 {
                use register = Qubit[4];
                PrepareInteger(y, register);
                MultiplyModFifteen(b, register);
                Adjoint MultiplyModFifteen(b, register);
                Adjoint PrepareInteger(y, register);
                Fact(CheckAllZero(register), $"Adjoint multiply by {b} did not undo the multiplication of {y}.");
                ResetAll(register);
            }
        }
    }

    /// ApplyQft maps |x⟩ to the product state ⊗_q (|0⟩ + e^(2πi·x·2^q / 2^n)|1⟩) / √2,
    /// which is the QFT with the little-endian convention used by EstimatePhase.
    /// The test applies the QFT, then undoes the expected product state qubit by qubit,
    /// and checks the register is back to |0…0⟩.
    operation QftMatchesDefinition() : Unit {
        let n = 8;
        for x in [0, 1, 2, 5, 37, 128, 200, 255] {
            use register = Qubit[n];
            PrepareInteger(x, register);
            ApplyQft(register);
            for q in 0..n - 1 {
                let angle = 2.0 * PI() * IntAsDouble((x * (1 <<< q)) % (1 <<< n)) / IntAsDouble(1 <<< n);
                R1(-angle, register[q]);
                H(register[q]);
            }
            Fact(CheckAllZero(register), $"QFT of |{x}⟩ did not match the definition.");
            ResetAll(register);
        }
    }

    /// Adjoint ApplyQft undoes ApplyQft.
    operation QftAdjointIsInverse() : Unit {
        for x in [0, 3, 77, 255] {
            use register = Qubit[8];
            PrepareInteger(x, register);
            ApplyQft(register);
            Adjoint ApplyQft(register);
            Adjoint PrepareInteger(x, register);
            Fact(CheckAllZero(register), $"Adjoint QFT did not undo the QFT of |{x}⟩.");
            ResetAll(register);
        }
    }

    /// For N = 15 every period divides 256, so phase estimation can only return
    /// multiples of 256 / r.
    operation PhaseEstimationOnlyReturnsMultiplesOfPeriodStep() : Unit {
        let size = 1 <<< CountingQubits();
        for a in CoprimeBases() {
            let r = MultiplicativeOrder(a, Modulus());
            for shot in 1..20 {
                let m = EstimatePhase(a);
                Fact(m >= 0 and m < size, $"Shot {shot}: measurement {m} is out of range.");
                Fact(m % (size / r) == 0, $"a = {a} (period {r}) measured {m}, which is not a multiple of {size / r}.");
            }
        }
    }

    /// Continued fractions recover the period from exact phases s / r.
    function PeriodFromPhaseRecoversExactPeriods() : Unit {
        Fact(PeriodFromPhase(64, 8, 15) == 4, "1/4 should give period 4.");
        Fact(PeriodFromPhase(192, 8, 15) == 4, "3/4 should give period 4.");
        Fact(PeriodFromPhase(128, 8, 15) == 2, "1/2 should give period 2.");
        Fact(PeriodFromPhase(0, 8, 15) == 1, "0 should give period 1.");
    }
}
