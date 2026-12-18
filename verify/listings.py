"""The scripts shown under each scene, and what they print.

Each is standalone: copy it, `pip install alkahest`, run it. They restate the proofs in
disk.py, cell.py and lander.py without the sampling and bookkeeping. `run_all` executes
every one and fails the build if its verdict disagrees with the verifier's.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

DISK = '''\
import alkahest as ak

pool = ak.ExprPool()
q = pool.rational
w, d, c = (pool.symbol(n) for n in ("w", "d", "c"))

# w = (speed / max)^2,  d = mass error / 3 %,  c = bore^2 error / its tolerance
R, a, tol = q(@MM@, 1000), q(40, 1000), q(1, 10_000)   # rim, bore, bore tolerance (m)
B = R**2
A = a**2 + tol**2 + 2*a*tol*c                        # bore^2
mass = 1 + q(3, 100)*d
W = q(1623**2, 10**6)                                # 15,500 rpm, stresses in MPa

spin   = q(8190, 4)*W*w*mass*(q(33, 10)*B + q(7, 10)*A)
blades = 120*(R + q(30, 1000))*W*w*mass              # traction at the rim

# (yield - bore stress) * (b^2 - a^2) / b^2
margin = ak.expand(((860 - spin)*(B - A) - 2*blades*B)/B)

try:
    proof = ak.prove_nonneg_on(margin, [w, d, c], [w, 1 - w, 1 - d**2, 1 - c**2])
    print("PROVED")
    print("recheck:", proof.verify())
    print(proof.identity)
except ak.SosError as e:
    print("REFUTED" if e.witness else "UNDECIDED")
    print(e.witness)
'''

CELL = '''\
import math
import alkahest as ak

pool = ak.ExprPool()
q = pool.rational
L1, L2, D = q(9, 10), q(8, 10), q(150, 100)   # links; fence minus tool radius (m)
stop = math.radians(@DEG@)

# Guess the worst pose, then evaluate it with rigorous rounding.
sh, el = pool.symbol("sh"), pool.symbol("el")
worst = math.atan2(0.8*math.sin(stop), 0.9 + 0.8*math.cos(stop))
clear = ak.interval_eval(D - L1*ak.cos(sh) - L2*ak.cos(sh - el),
                         {sh: ak.ArbBall(worst, 0.0), el: ak.ArbBall(stop, 0.0)})
print(f"worst pose clears by {1000*clear.mid:.3f} mm")

if clear.hi < 0:
    print("REFUTED")
    print(f"shoulder {math.degrees(worst):.2f} deg, elbow @DEG@ deg")
else:
    c, s, C, S, A, B = (pool.symbol(n) for n in ("c", "s", "C", "S", "A", "B"))
    k = q(math.ceil(math.cos(stop)*10**6) + 1, 10**6)

    # 1. cos(elbow) <= k for every bend the stop allows
    bend = ak.verified_sign(k - ak.cos(el), [(el, stop, 2.4)], "positive")

    # 2. reach^2 = (cA + sB)^2 <= A^2 + B^2, with A = L1 + L2 C and B = L2 S
    reach = ak.sos_decompose(
        ak.expand((A**2 + B**2)*(c**2 + s**2) - (c*A + s*B)**2), [A, B, c, s])

    # 3. A^2 + B^2 <= D^2
    fence = ak.prove_nonneg_on(
        ak.expand(D**2 - (L1 + L2*C)**2 - (L2*S)**2),
        [C, S], [k - C], equalities=[C**2 + S**2 - 1])

    ok = bend == "true" and reach.verify() and fence.verify()
    print("PROVED" if ok else "UNDECIDED")
    for p in (reach, fence):
        print(p.identity)
'''

LANDER_HEAD = '''\
import math
from fractions import Fraction as F
import alkahest as ak

pool = ak.ExprPool()
q = lambda v: pool.rational(F(v).numerator, F(v).denominator)
z = [pool.symbol(n) for n in ("x", "v", "a", "r")]   # offset, drift, tilt, tilt rate

wx, G, C, T = F(@BW@, 100), F(1281, 100), F(15, 100), 16
K = [2*wx**2/G, F(18, 5)*wx/G, F(2), F(2)]           # gimbal = K z
U = [K[0], K[1], K[2] + 1, K[3]]                     # tilt + gimbal
dot = lambda row: sum((q(k)*s for k, s in zip(row, z)), q(0))
'''

LANDER_PROOF = LANDER_HEAD + '''
# The funnel V = z'Pz and its decay rate. Found numerically, so not trusted.
alpha = F("@ALPHA@")
P = [[F(v) for v in row] for row in [
@P@
]]
outer = lambda r: [[a*b for b in r] for a in r]
mix = lambda a, M, b, N: [[a*M[i][j] + b*N[i][j] for j in range(4)] for i in range(4)]

def sos(M):   # z'Mz >= 0, by an exact sum of squares
    form = sum((q(M[i][j])*z[i]*z[j] for i in range(4) for j in range(4)), q(0))
    return ak.sos_decompose(ak.expand(form), z).verify()

# 1. Every start is inside V <= 1.
starts = [[a*F(9, 2), b*F(3, 10), c*F(1, 100), 0] for a in (1, -1) for b in (1, -1) for c in (1, -1)]
print("starts inside:", all(sum(P[i][j]*s[i]*s[j] for i in range(4) for j in range(4)) <= 1 for s in starts))

# 2. Inside it, the gimbal and thrust angles stay small.
gim, ang = F(13962, 10**5), F(2234, 10**4)           # just under 8 deg; 12.8 deg
print("gimbal under 8 deg:", sos(mix(gim**2, P, -1, outer(K))))
print("thrust angle small:", sos(mix(ang**2, P, -1, outer(U))))

# 3. There, the trigonometry lies between straight lines.
t = pool.symbol("t")
lo, hi, sec = F("@SIN@"), F("@TAN@"), F("@SEC@")
sign = lambda e, b: ak.verified_sign(e, [(t, 0.0, float(b))], "nonnegative") == "true"
print("sector bounds:", sign(ak.tan(t) - t, ang) and sign(q(hi)*t - ak.tan(t), ang)
      and sign(ak.sin(t) - q(lo)*t, gim) and sign(t - ak.sin(t), gim) and sign(q(sec)*ak.cos(t) - 1, ang))

# 4. V shrinks at every corner of those bounds, with thrust off by up to 5 %.
def shrinks(a, b):
    M = [[0, 1, 0, 0], [a*G*u for u in U], [0, 0, 0, 1], [-b*C*G*k for k in K]]
    PM = [[sum(P[i][k]*M[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    return sos([[-PM[i][j] - PM[j][i] - 2*alpha*P[i][j] for j in range(4)] for i in range(4)])
low, high = F(95, 100), F(105, 100)
print("funnel shrinks:", all(shrinks(a, b) for a in (low, high*hi) for b in (low*lo, high*sec)))

# 5. By touchdown, V is small enough to force |x| <= 2 m.
grow = F(math.floor(math.exp(2*alpha*T)*999), 1000)
assert ak.interval_eval(ak.exp(q(2*alpha*T)) - q(grow), {}).lo > 0
print("lands on the pad:", sos(mix(4*grow, P, -1, outer([1, 0, 0, 0]))))
print("PROVED")
'''

LANDER_REFUTE = LANDER_HEAD + '''
# One start, one constant thrust error. Every step is enclosed rigorously.
start, thrust = @START@, F("@MASS@")
rhs = [z[1], q(thrust*G)*ak.tan(dot(U)), z[3],
       q(-thrust*C*G)*ak.sin(dot(K))/ak.cos(dot(U))]
path = ak.verified_ode(rhs, z, None, start, (0, T), order=12, tol=1e-9)

def gimbal_at_least(box):   # degrees, whichever way it points
    lo = sum(min(float(k)*a, float(k)*b) for k, (a, b) in zip(K, box))
    hi = sum(max(float(k)*a, float(k)*b) for k, (a, b) in zip(K, box))
    return math.degrees(max(lo, -hi))

lo, hi = path.enclosures[-1][0]
peak = max(gimbal_at_least(box) for box in path.enclosures)
print(f"lands between {lo:.9f} and {hi:.9f} m (pad ends at 2)")
print(f"gimbal reaches at least {peak:.4f} deg (limit 8)")
print("REFUTED" if lo > 2 or hi < -2 or peak > 8 + 1e-6 else "UNDECIDED")
'''


def source(scene, row):
    if scene == "disk":
        return DISK.replace("@MM@", str(row["design"]))
    if scene == "cell":
        return CELL.replace("@DEG@", str(row["design"]))
    if row["verdict"] == "undecided":
        return None
    if row["verdict"] == "proved":
        import lander
        s = lander.sectors()
        P = "\n".join("    [" + ", ".join(f'"{v}"' for v in r) + "]," for r in row["P"])
        text = LANDER_PROOF.replace("@P@", P).replace("@ALPHA@", str(row["alpha"]))
        text = text.replace("@SIN@", str(s["sin"])).replace("@TAN@", str(s["tan"])).replace("@SEC@", str(s["sec"]))
    else:
        w = row["witness"]
        text = LANDER_REFUTE.replace("@START@", str(w["start"])).replace("@MASS@", str(w["mass"]))
    return text.replace("@BW@", str(row["design"]))


def run(job):
    scene, row = job
    code = source(scene, row)
    if code is None:
        return None
    env = dict(os.environ, RAYON_NUM_THREADS="1")
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=300)
    want = {"proved": "PROVED", "counterexample": "REFUTED", "undecided": "UNDECIDED"}[row["verdict"]]
    if p.returncode or want not in p.stdout.split("\n") or "False" in p.stdout:
        raise SystemExit(f"listing disagrees: {scene} {row['design']} wanted {want}\n{p.stdout}\n{p.stderr}")
    return {"code": code, "out": p.stdout.strip()}


def run_all(data):
    jobs = [(s, r) for s in ("disk", "cell", "lander") for r in data[s]]
    with ThreadPoolExecutor(6) as ex:
        done = list(ex.map(run, jobs))
    out = {}
    for (scene, row), item in zip(jobs, done):
        out.setdefault(scene, {})[row["design"]] = item
    return out
