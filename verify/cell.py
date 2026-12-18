"""Robot cell: no pose the controller permits puts the arm through the fence.

Links are straight and the fence bounds a half-space, so the arm is clear if its
joints are. The elbow reaches at most L1, so the wrist is the binding joint.

Write c, s for cos and sin of the shoulder and C, S for those of the elbow bend. The
wrist's horizontal reach is r = c A + s B with A = L1 + L2 C and B = L2 S, and turning
the base can only bring it closer to the fence by |r|. Three facts finish the proof:

  1. C <= k for every bend from the stop to its maximum              (verified_sign)
  2. (A^2 + B^2)(c^2 + s^2) - (c A + s B)^2 >= 0, so r^2 <= A^2 + B^2    (exact SOS)
  3. A^2 + B^2 <= (FENCE - TOOL)^2 whenever C <= k and C^2 + S^2 = 1 (exact Putinar)
"""
import math

import numpy as np

from common import SAMPLES, SEED, F, ak, rat, timed

L1, L2 = F(9, 10), F(8, 10)     # m
FENCE = F(158, 100)             # m from the base axis
TOOL = F(8, 100)                # m, radius of the tool around the wrist
YAW = (-1.2, 1.2)               # rad
SHOULDER = (0.2, 1.5)           # rad above horizontal
ELBOW_MAX = 2.4                 # rad of bend


def clearance(yaw, shoulder, elbow, cos=np.cos, num=float):
    reach = num(L1) * cos(shoulder) + num(L2) * cos(shoulder - elbow)
    return num(FENCE - TOOL) - reach * cos(yaw)


def prove(stop):
    """The three facts in the module docstring. Returns the two certificates, or None."""
    pool = ak.ExprPool()
    num = lambda v: rat(pool, v)
    e, c, s, C, S, A, B = (pool.symbol(n) for n in ("e", "c", "s", "C", "S", "A", "B"))
    k = F(math.ceil(math.cos(stop) * 10**6) + 1, 10**6)
    if ak.verified_sign(num(k) - ak.cos(e), [(e, stop, ELBOW_MAX)], "positive") != "true":
        return None
    reach = ak.sos_decompose(ak.expand((A**2 + B**2) * (c**2 + s**2) - (c * A + s * B) ** 2), [A, B, c, s])
    gap = ak.expand(num((FENCE - TOOL) ** 2) - (num(L1) + num(L2) * C) ** 2 - (num(L2) * S) ** 2)
    try:
        fence = ak.prove_nonneg_on(gap, [C, S], [num(k) - C], equalities=[C**2 + S**2 - 1])
    except ak.SosError:
        return None
    assert reach.verify() and fence.verify()
    return [reach, fence]


def verify(stop_deg):
    stop = math.radians(stop_deg)
    out = {"design": stop_deg}
    # The check an engineer would run by hand: arm straight ahead, forearm level.
    nominal = float(clearance(0.0, stop, stop))
    out["nominal"] = {"value": nominal, "pass": nominal > 0}

    rng = np.random.default_rng(SEED)
    s = clearance(rng.uniform(*YAW, SAMPLES), rng.uniform(*SHOULDER, SAMPLES), rng.uniform(stop, ELBOW_MAX, SAMPLES))
    out["samples"] = {"failures": int((s <= 0).sum()), "worst": float(s.min())}

    pool = ak.ExprPool()
    q = [pool.symbol(n) for n in ("yaw", "shoulder", "elbow")]
    num = lambda v: rat(pool, v)
    expr = clearance(*q, cos=ak.cos, num=num)

    def witness():
        """Guess the worst pose in floating point, then evaluate it in ball arithmetic."""
        l1, l2 = float(L1), float(L2)
        sh = math.atan2(l2 * math.sin(stop), l1 + l2 * math.cos(stop))
        pose = [0.0, min(max(sh, SHOULDER[0]), SHOULDER[1]), stop]
        ball = ak.interval_eval(expr, {v: ak.ArbBall(x, 0.0) for v, x in zip(q, pose)})
        return pose, ball

    def decide():
        pose, ball = witness()
        if ball.hi < 0:
            return "counterexample"
        certs = prove(stop)
        if certs is None:
            return "undecided"
        out["lean"] = [c.to_lean() for c in certs]
        return "proved"

    out["verdict"], out["ms"] = timed(decide)
    pose, ball = witness()
    out["witness"] = dict(zip(("yaw", "shoulder", "elbow"), pose))
    out["value"] = ball.mid
    return out


DESIGNS = range(30, 62, 1)
