"""Turbine disk: the bore never reaches yield, for every speed and every in-tolerance part.

Thin annular disk in plane stress. The peak hoop stress is at the bore (radius a):

    s = rho w^2/4 [(3+nu) b^2 + (1-nu) a^2]  +  2 p b^2 / (b^2 - a^2)

with the blades smeared into a rim traction p = mu r_c w^2. Multiplying the
requirement s <= s_y by (b^2 - a^2) / b^2 > 0 leaves a polynomial, so the claim is
"a polynomial is non-negative on a box", which has an exact certificate.
"""
import numpy as np

from common import SAMPLES, SEED, F, ak, rat, timed

YIELD = F(860)            # MPa, Inconel 718 near 650 C
RHO = F(8190)             # kg/m3
NU = F(3, 10)
OMEGA = F(1623)           # rad/s, 15 500 rpm
BORE = F(40, 1000)        # m
BLADES = F(120)           # kg of blade per m2 of rim
BLADE_ARM = F(30, 1000)   # blade centroid beyond the rim, m
TOL_MASS = F(3, 100)      # density and blade mass, +-3 %
TOL_BORE = F(1, 10_000)   # bore radius, +-0.1 mm


def margin(R, w, d, c, num):
    """Scaled yield margin. w = (speed/max)^2, d = mass tolerance, c = bore^2 tolerance."""
    W, B = OMEGA**2 / 10**6, R * R
    lo, hi = (BORE - TOL_BORE) ** 2, (BORE + TOL_BORE) ** 2
    A = num((lo + hi) / 2) + num((hi - lo) / 2) * c
    mass = num(1) + num(TOL_MASS) * d
    return (
        num(YIELD / B) * (num(B) - A)
        - num(RHO * W / 4 / B) * mass * w * (num((3 + NU) * B) + num(1 - NU) * A) * (num(B) - A)
        - num(2 * BLADES * W * (R + BLADE_ARM)) * mass * w
    )


def stress(R, w, d, c):
    m = margin(R, w, d, c, float)
    lo, hi = float((BORE - TOL_BORE) ** 2), float((BORE + TOL_BORE) ** 2)
    A = (lo + hi) / 2 + (hi - lo) / 2 * c
    B = float(R) ** 2
    return float(YIELD) - m * B / (B - A)


def verify(R_mm):
    R = F(R_mm, 1000)
    pool = ak.ExprPool()
    w, d, c = (pool.symbol(n) for n in ("w", "d", "c"))
    target = ak.expand(margin(R, w, d, c, lambda v: rat(pool, v)))
    out = {"design": R_mm, "nominal": {"value": stress(R, 1.0, 0.0, 0.0)}}
    out["nominal"]["pass"] = out["nominal"]["value"] <= float(YIELD)

    rng = np.random.default_rng(SEED)
    s = stress(R, rng.uniform(0, 1, SAMPLES) ** 2, rng.uniform(-1, 1, SAMPLES), rng.uniform(-1, 1, SAMPLES))
    out["samples"] = {"failures": int((s > float(YIELD)).sum()), "worst": float(s.max())}

    box = [w, 1 - w, 1 - d**2, 1 - c**2]

    def prove():
        try:
            return ak.prove_nonneg_on(target, [w, d, c], box)
        except ak.SosError as e:
            return e

    res, out["ms"] = timed(prove)
    if isinstance(res, ak.PositivityCertificate):
        assert res.verify()
        out.update(verdict="proved", value=stress(R, 1.0, 1.0, 1.0), lean=res.to_lean())
    elif getattr(res, "witness", None):
        z = {str(k): F(str(v)) for k, v in res.witness.items()}
        exact = margin(R, z["w"], z["d"], z["c"], F)
        assert exact < 0 and 0 <= z["w"] <= 1 and abs(z["d"]) <= 1 and abs(z["c"]) <= 1
        out.update(verdict="counterexample", witness={k: float(v) for k, v in z.items()},
                   value=stress(R, *(float(z[k]) for k in "wdc")))
    else:
        out["verdict"] = "undecided"
    return out


DESIGNS = range(170, 222, 2)
