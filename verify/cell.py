"""Robot cell: no pose the controller permits puts the arm through the fence.

Links are straight and the fence bounds a half-space, so the arm is clear if its
joints are. The elbow reaches at most L1, so the wrist is the binding joint. Its
clearance is a trigonometric function of three joint angles; Taylor models bound
it over the whole box of permitted angles.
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
    box = [(q[0], *YAW), (q[1], *SHOULDER), (q[2], stop, ELBOW_MAX)]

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
        return {"true": "proved", "false": "counterexample"}.get(
            ak.verified_sign(expr, box, "positive"), "undecided")

    out["verdict"], out["ms"] = timed(decide)
    pose, ball = witness()
    out["witness"] = dict(zip(("yaw", "shoulder", "elbow"), pose))
    out["value"] = ball.mid
    return out


DESIGNS = range(30, 62, 1)
