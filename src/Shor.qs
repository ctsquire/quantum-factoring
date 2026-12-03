/// # Shor's algorithm for N = 15
///
/// Factors 15 on a simulated quantum computer using Shor's period-finding approach:
///
/// 1. Pick a base `a` that is coprime to N.
/// 2. Use quantum phase estimation to find the period `r` of f(x) = a^x mod N
///    (the smallest r > 0 with a^r ≡ 1 mod N).
/// 3. If r is even and a^(r/2) ≢ −1 mod N, then gcd(a^(r/2) ± 1, N) are factors of N.
///
/// Only step 2 is quantum. It is the step that is exponentially faster on a quantum
/// computer, and it is why RSA (whose security rests on factoring being hard) needs
/// replacing with post-quantum algorithms such as ML-KEM (FIPS 203).
///
/// Written for the Azure Quantum Development Kit (QDK) 1.x.
namespace QuantumFactoring {
    import Std.Convert.*;
    import Std.Diagnostics.*;
    import Std.Math.*;
    import Std.Measurement.*;
    import Std.Random.*;

    /// The number being factored.
    function Modulus() : Int { 15 }

    /// Size of the phase-estimation ("counting") register.
    /// 8 qubits give a phase resolution of 1/256, which is plenty for N = 15.
    function CountingQubits() : Int { 8 }

    /// The bases a, 1 < a < 15, with gcd(a, 15) = 1. These are the only bases for which
    /// period finding is needed; any other base already shares a factor with 15.
    function CoprimeBases() : Int[] { [2, 4, 7, 8, 11, 13, 14] }

    /// Entry point: factors 15 and returns the two factors.
    @EntryPoint()
    operation Main() : (Int, Int) {
        let n = Modulus();
        let bases = CoprimeBases();
        let maxAttempts = 20;

        mutable factors = (1, n);
        mutable found = false;
        mutable attempt = 0;

        while not found and attempt < maxAttempts {
            set attempt += 1;

            // A full implementation would first pick any a and check gcd(a, N) classically.
            // Here we only pick bases coprime to 15 so that every attempt uses the quantum step.
            let a = bases[DrawRandomInt(0, Length(bases) - 1)];

            let m = EstimatePhase(a);
            let r = PeriodFromPhase(m, CountingQubits(), n);
            Message($"Attempt {attempt}: a = {a}, measured {m}/{1 <<< CountingQubits()}, period guess r = {r}");

            if ExpModI(a, r, n) != 1 {
                Message("  r is not the period of a (unlucky measurement), retrying.");
            } elif r % 2 == 1 {
                Message("  r is odd, retrying with a new base.");
            } else {
                let half = ExpModI(a, r / 2, n);
                if half == n - 1 {
                    Message($"  a^(r/2) ≡ −1 mod {n}, which only gives trivial factors, retrying.");
                } else {
                    let p = GreatestCommonDivisorI(half - 1, n);
                    let q = GreatestCommonDivisorI(half + 1, n);
                    Message($"  gcd({half} − 1, {n}) = {p}, gcd({half} + 1, {n}) = {q}");
                    if p == 1 or p == n or q == 1 or q == n {
                        // Happens if r is a multiple of the true period rather than the period itself.
                        Message("  Only trivial factors, retrying.");
                    } else {
                        set factors = (p, q);
                        set found = true;
                    }
                }
            }
        }

        if not found {
            fail $"No factors found after {maxAttempts} attempts.";
        }

        let (p, q) = factors;
        Message($"{n} = {p} × {q}");
        return factors;
    }

    /// Quantum phase estimation of the unitary U_a |y⟩ = |a·y mod 15⟩.
    ///
    /// Returns the integer m read from the counting register. The phase m / 2^n is
    /// close to s / r for a random s in 0..r−1, where r is the period of a mod 15.
    operation EstimatePhase(a : Int) : Int {
        let n = CountingQubits();
        use counting = Qubit[n];
        use work = Qubit[4];

        // The work register starts in |1⟩, which is an equal superposition of U_a's eigenvectors.
        X(work[0]);

        // Put the counting register into a uniform superposition.
        for q in counting {
            H(q);
        }

        // Counting qubit j controls U_a^(2^j). We compute a^(2^j) mod 15 classically,
        // so each controlled power is a single modular multiplication.
        for j in 0..n - 1 {
            let multiplier = ExpModI(a, 1 <<< j, Modulus());
            Controlled MultiplyModFifteen([counting[j]], (multiplier, work));
        }

        // The inverse QFT turns the phase pattern into a readable integer.
        Adjoint ApplyQft(counting);

        let m = ResultArrayAsInt(MResetEachZ(counting));
        ResetAll(work);
        return m;
    }

    /// Applies |y⟩ ↦ |b·y mod 15⟩ to a 4-qubit little-endian register, for b coprime to 15.
    ///
    /// For N = 15 this needs no arithmetic circuit:
    /// - multiplying by 2, 4 or 8 mod 15 is a cyclic rotation of the four bits, and
    /// - multiplying by 15 − k is multiplying by k and then negating, and negation mod 15
    ///   (y ↦ 15 − y) is flipping every bit.
    operation MultiplyModFifteen(b : Int, y : Qubit[]) : Unit is Adj + Ctl {
        Fact(Length(y) == 4, "The register must have 4 qubits.");
        Fact(b > 0 and b < 15 and GreatestCommonDivisorI(b, 15) == 1, "b must be coprime to 15.");

        if b == 2 or b == 13 {
            // Rotate left by one bit: multiply by 2.
            SWAP(y[2], y[3]);
            SWAP(y[1], y[2]);
            SWAP(y[0], y[1]);
        } elif b == 7 or b == 8 {
            // Rotate right by one bit: multiply by 8 (the inverse of 2 mod 15).
            SWAP(y[0], y[1]);
            SWAP(y[1], y[2]);
            SWAP(y[2], y[3]);
        } elif b == 4 or b == 11 {
            // Rotate by two bits: multiply by 4.
            SWAP(y[1], y[3]);
            SWAP(y[0], y[2]);
        }

        if b == 7 or b == 11 or b == 13 or b == 14 {
            // Negate mod 15: 7 = −8, 11 = −4, 13 = −2 and 14 = −1.
            for q in y {
                X(q);
            }
        }
    }

    /// Quantum Fourier transform on a little-endian register:
    /// |x⟩ ↦ 2^(−n/2) Σ_k exp(2πi·x·k / 2^n) |k⟩.
    operation ApplyQft(qs : Qubit[]) : Unit is Adj + Ctl {
        let n = Length(qs);
        for i in (n - 1)..-1..0 {
            H(qs[i]);
            for j in (i - 1)..-1..0 {
                Controlled R1([qs[j]], (PI() / IntAsDouble(1 <<< (i - j)), qs[i]));
            }
        }
        for i in 0..(n / 2 - 1) {
            SWAP(qs[i], qs[n - 1 - i]);
        }
    }

    /// Recovers a period guess r from a measured phase m / 2^bits, using continued fractions.
    /// Returns the denominator of the closest fraction s/r to m / 2^bits with r ≤ maxPeriod.
    function PeriodFromPhase(m : Int, bits : Int, maxPeriod : Int) : Int {
        // Convergents h/k of the continued fraction of m / 2^bits.
        mutable (hPrev, h) = (0, 1);
        mutable (kPrev, k) = (1, 0);
        mutable (num, den) = (m, 1 <<< bits);
        mutable best = 1;
        mutable done = false;

        while den != 0 and not done {
            let quotient = num / den;
            set (num, den) = (den, num - quotient * den);
            let (hNext, kNext) = (quotient * h + hPrev, quotient * k + kPrev);
            if kNext > maxPeriod {
                set done = true;
            } else {
                set (hPrev, h) = (h, hNext);
                set (kPrev, k) = (k, kNext);
                set best = kNext;
            }
        }

        return best;
    }
}
