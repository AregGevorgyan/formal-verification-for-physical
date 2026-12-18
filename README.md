# Formal verification for physical designs

**Demo: https://areggevorgyan.github.io/formal-verification-for-physical/**

Three physical designs, each with one parameter to choose. For every choice,
[Alkahest](https://github.com/alkahest-cas/alkahest) returns a proof that covers every case in
tolerance, a concrete case that breaks the design, or "undecided".

| Scene | Claim | Method |
|---|---|---|
| Turbine disk | Bore stress stays below yield at every speed and in-tolerance part | Exact Putinar certificate (`prove_nonneg_on`), checked by Lean |
| Robot cell | No permitted pose reaches the fence | Cauchy–Schwarz on the two links plus a linear bound (`sos_decompose`, `prove_nonneg_on`), checked by Lean, with the elbow stop bounded by `verified_sign` |
| Booster landing | Every start stays within the gimbal limit and lands on the pad | Lyapunov funnel: exact sums of squares (`sos_decompose`), checked by Lean, plus sector bounds (`verified_sign`) |

Disk counterexamples are exact rational points. Cell counterexamples are poses evaluated in ball
arithmetic. Lander counterexamples are single trajectories enclosed by `verified_ode`.

The dropdown under each scene shows a standalone script for the current setting and what it printed.
`verify/listings.py` runs all of them and fails the build if one disagrees with the verifier.

Each scene has a design that passes its nominal check and 10,000 random cases and is still refuted:
disk 196 mm, cell 56°, lander 0.14 rad/s.

## What is trusted

- **The models.** Thin elastic disk in plane stress, no thermal load. Rigid arm with one tool sphere.
  Planar rigid booster whose vertical motion is tracked exactly. The proofs say nothing about the
  gap between these and hardware.
- **Alkahest**, for the cell's cosine bound, the lander's sector bounds and the ODE enclosures.
- **The glue.** Lean checks the polynomial inequalities. The steps from those to the engineering
  claim are in the docstrings in `verify/`, not in Lean.

The search for the lander's Lyapunov matrix is floating point and is not trusted. Its output is
rounded to rationals, and everything claimed about it is proved exactly. The time shown on the
site includes it.

## Run it

```bash
pip install -r verify/requirements.txt
python verify/build.py                              # recompute every verdict and certificate
cd lean && lake exe cache get && lake build         # check the certificates
cd site && npm ci && npm run dev                    # open the site
```
