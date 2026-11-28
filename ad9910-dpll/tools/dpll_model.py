#!/usr/bin/env python3
"""Discrete DPLL model matching the formal firmware (configurable timer clock,
DDS sysclk, write latency, 32-bit FTW, 16-bit POW, 10 kHz update ceiling,
0.3 deg deadband). Reports steady-state phase error and the equivalent circle
radial deviation for a 4 div radius."""
import math
import os

FT = float(os.environ.get("DPLL_TIMER_HZ", 24e6))
FSYS = float(os.environ.get("DPLL_FSYS_HZ", 8e8))
KP = 0.35
DEAD = 0.30
LAT = float(os.environ.get("DPLL_LATENCY_S", 5e-6))
CIRCLE_R = 4.0      # div


def wrap180(e):
    while e >= 180.0:
        e -= 360.0
    while e < -180.0:
        e += 360.0
    return e


def wrap360(p):
    p = math.fmod(p, 360.0)
    if p < 0.0:
        p += 360.0
    return p


def decim_for(f):
    u = 10000.0
    if f < u * 1.5: return 1
    if f < u * 2.5: return 2
    if f < u * 3.5: return 3
    if f < u * 4.5: return 4
    if f < u * 5.5: return 5
    if f < u * 6.5: return 6
    if f < u * 7.5: return 7
    if f < u * 8.5: return 8
    return 10


def sim(f_ref, n, target_deg, t_end=0.25, phi0=None, ftw0=None):
    period = 1.0 / f_ref
    ftw = ftw0 if ftw0 is not None else int(round(n * f_ref * 2**32 / FSYS))
    f_dds = ftw * FSYS / 2**32
    pow_deg = 270.0 if phi0 is None else phi0
    phi = pow_deg / 360.0          # DDS phase offset in cycles
    theta = phi                    # accumulator phase at t=0 (cycles)
    e_filt = 0.0
    f_filt = 0.0
    decim = 1
    dec_cnt = 0
    pending = []                   # (t_apply, delta_phi_cycles)
    t_prev = 0.0
    last_ref_ticks = None
    errs = []
    locks = []
    e_last = 0.0

    n_edges = int(t_end * f_ref)
    for k in range(n_edges + 1):
        t = k * period
        dt = t - t_prev
        theta += f_dds * dt
        t_prev = t
        for ap in [p for p in pending if p[0] <= t]:
            theta += ap[1]
            pending.remove(ap)

        ccr3 = int(round(t * FT))
        frac = theta - math.floor(theta)
        t_last = t - frac / f_dds
        ccr4 = int(round(t_last * FT))
        if last_ref_ticks is None:
            last_ref_ticks = ccr3
            continue
        period_ticks = ccr3 - last_ref_ticks
        last_ref_ticks = ccr3
        if period_ticks <= 0:
            continue

        f_raw = FT / period_ticks
        if f_filt < 1.0:
            f_filt = f_raw
            decim = decim_for(f_filt)
        else:
            f_filt += 0.20 * (f_raw - f_filt)
            if (k & 63) == 0:
                decim = decim_for(f_filt)

        dec_cnt += 1
        if dec_cnt < decim:
            continue
        dec_cnt = 0

        t_dds = period_ticks / float(n)
        d = ccr4 - ccr3
        delay = math.fmod(float(d), t_dds)
        if delay < 0.0:
            delay += t_dds
        e = wrap180(delay * 360.0 / t_dds - target_deg)
        e_filt += 0.5 * (e - e_filt)
        e_last = e_filt

        ftw_new = int(round(n * f_filt * 2**32 / FSYS))
        if abs(ftw_new - ftw) > 8:
            ftw = ftw_new
            f_dds = ftw * FSYS / 2**32

        if abs(e_filt) > DEAD:
            pow_new = wrap360(pow_deg + KP * e_filt)
            delta = (pow_new - pow_deg) / 360.0
            pending.append((t + LAT, delta))
            pow_deg = pow_new

        errs.append(e_filt)
        locks.append(1 if abs(e_filt) < 1.0 else 0)

    tail = errs[-max(1, int(len(errs) * 0.2)):]
    max_err = max(abs(x) for x in tail) if tail else 0.0
    mean_err = sum(tail) / len(tail) if tail else 0.0
    dev = CIRCLE_R * math.sin(math.radians(max_err) / 2.0)
    return max_err, mean_err, dev, pow_deg, ftw


if __name__ == "__main__":
    print(" n  f_ref    target   max|e|    mean e    circle_dev   POW     FTW")
    for n, target in ((1, 90.0), (2, 0.0)):
        for f in (1000.0, 10000.0, 50000.0, 100000.0):
            mx, mn, dev, pw, ftw = sim(f, n, target)
            print(f"{n:2d} {f:8.0f} {target:7.1f} {mx:8.3f} {mn:9.3f} {dev:11.4f} {pw:7.1f} {ftw:10d}")
