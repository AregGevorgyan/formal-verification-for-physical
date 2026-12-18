"""Booster landing: every start in the box stays inside the gimbal limit and hits the pad.

Planar rigid body, vertical motion tracked exactly, state z = (x, v, tilt, rate):

    x''    =  m G tan(tilt + gimbal)
    tilt'' = -m C G sin(gimbal) / cos(tilt + gimbal)
    gimbal = K z,   m in [0.95, 1.05] unknown and free to vary in time

Proof: a quadratic funnel V = z'Pz that contains the start box and shrinks at rate
2*alpha. P comes from an untrusted float LMI solve and is rounded to rationals;
everything that is then claimed about it is proved exactly by Alkahest:

  1. inside V <= 1 the gimbal and thrust angles respect their limits     (exact SOS)
  2. there, tan and sin/cos lie in linear sectors                  (verified_sign)
  3. V' <= -2 alpha V at each sector vertex, hence between them          (exact SOS)
  4. the start box lies in V <= 1                             (rational arithmetic)
  5. V <= exp(-2 alpha T) implies |x| <= pad at touchdown                (exact SOS)
"""
import itertools
import math
import warnings

import cvxpy as cp
import numpy as np

from common import SAMPLES, SEED, F, ak, rat, timed

G, C, T = F(1281, 100), F(15, 100), 16
KT, KW = F(2), F(2)
ERR = F(5, 100)
GIMBAL = F(13962, 100_000)       # rad, just under 8 degrees
ANGLE = F(2234, 10_000)          # rad, bound on tilt + gimbal
PAD = F(2)
START = (F(9, 2), F(3, 10), F(1, 100), F(0))
SCALE = np.diag([1, 0.3, 0.05, 0.1])


def gains(wx):
    K = [KT * wx * wx / G, KT * F(9, 5) * wx / G, KT, KW]
    return K, [K[0], K[1], K[2] + 1, K[3]]


def sectors():
    up = lambda v: F(math.ceil(v * 10**6) + 1, 10**6)
    dn = lambda v: F(math.floor(v * 10**6) - 1, 10**6)
    return dict(tan=up(math.tan(ANGLE) / float(ANGLE)), sin=dn(math.sin(GIMBAL) / float(GIMBAL)),
                sec=up(1 / math.cos(ANGLE)))


def vertices(wx):
    K, U = gains(wx)
    s = sectors()
    for a in ((1 - ERR), (1 + ERR) * s["tan"]):
        for b in ((1 - ERR) * s["sin"], (1 + ERR) * s["sec"]):
            yield [[0, 1, 0, 0], [a * G * u for u in U], [0, 0, 0, 1], [-b * C * G * k for k in K]]


def corners():
    for sg in itertools.product((1, -1), repeat=3):
        yield [START[0] * sg[0], START[1] * sg[1], START[2] * sg[2], F(0)]


def search(wx):
    """Untrusted: propose (P, alpha) numerically. Returns None if the solver finds nothing."""
    K, U = (np.array(v, float) for v in gains(wx))
    Si, best = np.linalg.inv(SCALE), None
    for alpha in (F(n, 100) for n in range(5, 28)):
        Q = cp.Variable((4, 4), symmetric=True)
        k, u = K @ SCALE, U @ SCALE
        cons = [Q >> 1e-6 * np.eye(4), k @ Q @ k <= 0.999 * float(GIMBAL) ** 2, u @ Q @ u <= 0.999 * float(ANGLE) ** 2]
        for A in vertices(wx):
            A = Si @ np.array(A, float) @ SCALE
            # ask for slightly faster decay than is claimed, so rounding P cannot break the proof
            cons.append(A @ Q + Q @ A.T + (2 * float(alpha) + 2e-3) * Q << 0)
        for z in corners():
            z = Si @ np.array(z, float)
            cons.append(cp.bmat([[np.ones((1, 1)) * 0.999, z[None, :]], [z[:, None], Q]]) >> 0)
        prob = cp.Problem(cp.Minimize(Q[0, 0]), cons)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                prob.solve(solver="CLARABEL")
            except cp.SolverError:
                continue
        if prob.status != "optimal":
            continue
        r = math.sqrt(Q.value[0, 0]) * math.exp(-float(alpha) * T)
        if best is None or r < best[0]:
            best = (r, alpha, Si @ np.linalg.inv(Q.value) @ Si)
    if best is None:
        return None
    P = best[2]
    P = [[F(round((P[i, j] + P[j, i]) / 2 * 10**9), 10**9) for j in range(4)] for i in range(4)]
    return P, best[1]


def check(wx, P, alpha):
    """Trusted: prove the five facts. Returns the Lean sources, or None if any step fails."""
    pool = ak.ExprPool()
    z = [pool.symbol(n) for n in ("x", "v", "a", "r")]
    num = lambda v: rat(pool, v)
    K, U = gains(wx)
    s = sectors()

    def quad(M):
        """z'Mz with like terms already collected."""
        return sum((num(M[i][i]) * z[i] ** 2 for i in range(4)), num(0)) + sum(
            (num(M[i][j] + M[j][i]) * z[i] * z[j] for i in range(4) for j in range(i)), num(0))

    outer = lambda row: [[a * b for b in row] for a in row]
    comb = lambda p, M, q_, N: [[p * M[i][j] + q_ * N[i][j] for j in range(4)] for i in range(4)]

    t = pool.symbol("t")
    g, u = float(GIMBAL), float(ANGLE)
    facts = [
        (ak.tan(t) - t, [(t, 0.0, u)]),
        (num(s["tan"]) * t - ak.tan(t), [(t, 0.0, u)]),
        (ak.sin(t) - num(s["sin"]) * t, [(t, 0.0, g)]),
        (t - ak.sin(t), [(t, 0.0, g)]),
        (num(s["sec"]) * ak.cos(t) - 1, [(t, 0.0, u)]),
    ]
    if any(ak.verified_sign(e, box, "nonnegative") != "true" for e, box in facts):
        return None

    for c in corners():
        if sum(P[i][j] * c[i] * c[j] for i in range(4) for j in range(4)) > 1:
            return None

    # a rational lower bound for exp(2 alpha T), itself checked in ball arithmetic
    growth = F(math.floor(math.exp(2 * float(alpha) * T) * 999), 1000)
    if ak.interval_eval(ak.exp(num(2 * alpha * T)) - num(growth), {}).lo <= 0:
        return None

    goals = [comb(GIMBAL**2, P, -1, outer(K)), comb(ANGLE**2, P, -1, outer(U))]
    for A in vertices(wx):
        PA = [[sum(P[i][k] * A[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
        goals.append([[-(PA[i][j] + PA[j][i]) - 2 * alpha * P[i][j] for j in range(4)] for i in range(4)])
    goals.append(comb(PAD**2 * growth, P, -1, outer([F(1), F(0), F(0), F(0)])))
    # Cheap float screen: a goal with a negative eigenvalue has no certificate to look for.
    if any(np.linalg.eigvalsh(np.array(M, float))[0] <= 0 for M in goals):
        return None
    lean = []
    for M in goals:
        try:
            cert = ak.sos_decompose(quad(M), z)
        except ak.SosError:
            return None
        assert cert.verify()
        lean.append(cert.to_lean())
    return lean


def refute(wx):
    """Enclose one concrete trajectory rigorously and look for a certain violation."""
    K, U = gains(wx)
    cases = [(c, m) for c in corners() for m in (1 + ERR, 1 - ERR)]
    miss, peak = simulate(wx, [c for c, _ in cases], np.array([float(m) for _, m in cases]))
    score = np.maximum(miss / 2, peak / 8)
    if score.max() <= 1:
        return None
    start, mass = cases[int(score.argmax())]

    pool = ak.ExprPool()
    z = [pool.symbol(n) for n in ("x", "v", "a", "r")]
    num = lambda v: rat(pool, v)
    dot = lambda row: sum((num(k) * s for k, s in zip(row, z)), num(0))
    rhs = [z[1], num(mass * G) * ak.tan(dot(U)), z[3],
           num(-mass * C * G) * ak.sin(dot(K)) / ak.cos(dot(U))]
    sol = ak.verified_ode(rhs, z, None, [float(v) for v in start], (0, T), order=12, tol=1e-9)
    case = dict(start=[float(v) for v in start], mass=float(mass))
    for time, e in zip(sol.times, sol.enclosures):
        lo = sum(min(float(k) * a, float(k) * b) for k, (a, b) in zip(K, e))
        hi = sum(max(float(k) * a, float(k) * b) for k, (a, b) in zip(K, e))
        # 1e-9 dwarfs the rounding in the two sums above
        if lo > math.radians(8) + 1e-9 or hi < -math.radians(8) - 1e-9:
            peak_deg = float(peak[int(score.argmax())])
            return dict(case, kind="gimbal", t=float(time), value=peak_deg)
    lo, hi = sol.enclosures[-1][0]
    if lo > 2 or hi < -2:
        return dict(case, kind="pad", t=float(T), value=abs(lo))
    return None


def simulate(wx, z0, mass, h=0.02):
    """Plain RK4 over many starts at once. Returns (miss distance, peak gimbal in degrees)."""
    K, U = (np.array(v, float) for v in gains(wx))
    z, peak = np.array(z0, float), 0.0

    def f(z):
        d, u = z @ K, z @ U
        return np.stack([z[:, 1], mass * float(G) * np.tan(u), z[:, 3],
                         -mass * float(C * G) * np.sin(d) / np.cos(u)], 1)

    for _ in range(round(T / h)):
        peak = np.maximum(peak, np.abs(z @ K))
        a = f(z); b = f(z + h / 2 * a); c = f(z + h / 2 * b); d = f(z + h * c)
        z = z + h / 6 * (a + 2 * b + 2 * c + d)
    return np.abs(z[:, 0]), np.degrees(np.maximum(peak, np.abs(z @ K)))


def verify(design):
    wx = F(design, 100)
    out = {"design": design}
    miss, peak = simulate(wx, [[4.0, 0, 0, 0]], np.ones(1))
    out["nominal"] = {"pass": bool(miss[0] <= 2 and peak[0] <= 8), "miss": float(miss[0]), "gimbal": float(peak[0])}

    rng = np.random.default_rng(SEED)
    z0 = rng.uniform(-1, 1, (SAMPLES, 4)) * np.array(START, float)
    miss, peak = simulate(wx, z0, rng.uniform(0.95, 1.05, SAMPLES))
    out["samples"] = {"failures": int(((miss > 2) | (peak > 8)).sum()), "miss": float(miss.max()), "gimbal": float(peak.max())}

    bad, ms = timed(lambda: refute(wx))
    if bad:
        return dict(out, verdict="counterexample", witness=bad, ms=ms)
    found, out["search_ms"] = timed(lambda: search(wx))
    lean, ms2 = timed(lambda: check(wx, *found)) if found else (None, 0.0)
    if not lean:
        return dict(out, verdict="undecided", ms=ms + ms2)
    P, alpha = found
    Pi = np.linalg.inv(np.array(P, float))
    return dict(out, verdict="proved", ms=ms2, lean=lean, alpha=float(alpha),
                P=[[str(v) for v in row] for row in P],
                funnel=[float(math.sqrt(Pi[0, 0])), float(math.sqrt(Pi[0, 0]) * math.exp(-float(alpha) * T))])


DESIGNS = range(10, 42, 1)
