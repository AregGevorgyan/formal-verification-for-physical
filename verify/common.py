"""Shared helpers. Every number that reaches a proof is an exact rational."""
import time
from fractions import Fraction as F

import alkahest as ak

SAMPLES = 10_000
SEED = 0


def rat(pool, value):
    f = F(value)
    return pool.rational(f.numerator, f.denominator)


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return out, (time.perf_counter() - t) * 1000


__all__ = ["ak", "F", "rat", "timed", "SAMPLES", "SEED"]
