#!/usr/bin/env python3
r"""
audit_zero_divisors.py - Audit Non-Invertible Affine Transformations and Zero Divisors on Z_n

Explores the didactic mechanics of singular affine transformations x |-> ax + b (mod n)
where gcd(a, n) > 1 or a = 0:
  - Kernel and zero divisors
  - Image cosets and cardinality collapse
  - Block collisions and degeneration into lower-dimensional simplexes
  - Orbit structure: transient pre-period tau and attractor cycle length c_attr

Author: Gemma Knee & Antigra Vitti
Date: November 2026
"""

import argparse
import math
import re

def analyze_singular_operator(n, a, b=0):
    g = math.gcd(a, n)
    is_invertible = (g == 1)
    
    # Kernel: elements z in Z_n such that a*z = 0 (mod n)
    kernel = [z for z in range(n) if (a * z) % n == 0]
    zero_divisors = [z for z in kernel if z != 0]
    
    # Image: elements y in Z_n such that y = a*x + b (mod n) for some x
    image = sorted(list(set((a * x + b) % n for x in range(n))))
    image_size = len(image)
    
    # Fiber collisions: for each y in image, which x map to it?
    fibers = {}
    for x in range(n):
        y = (a * x + b) % n
        fibers.setdefault(y, []).append(x)
        
    return {
        "n": n, "a": a, "b": b, "gcd": g,
        "is_invertible": is_invertible,
        "kernel": kernel,
        "zero_divisors": zero_divisors,
        "image": image,
        "image_size": image_size,
        "fibers": fibers
    }

def trace_mosaic_trajectory(mosaic_blocks, n, a, b=0, max_steps=64):
    def norm_state(m):
        # Keep unique elements per block for set-theoretic comparison
        return tuple(sorted(tuple(sorted(set(blk))) for blk in m))

    history = [mosaic_blocks]
    state_history = [norm_state(mosaic_blocks)]
    
    transient = None
    attractor_period = None
    
    curr = mosaic_blocks
    for step in range(1, max_steps + 1):
        nxt = []
        for blk in curr:
            nxt.append([(x * a + b) % n for x in blk])
        history.append(nxt)
        ns = norm_state(nxt)
        
        if ns in state_history:
            prev_idx = state_history.index(ns)
            transient = prev_idx
            attractor_period = step - prev_idx
            break
        state_history.append(ns)
        curr = nxt
        
    return history, state_history, transient, attractor_period

def main():
    parser = argparse.ArgumentParser(description="Audit zero-divisor affine transformations on Z_n.")
    parser.add_argument("-n", "--ring", type=int, default=12, help="Ring size n (default: 12)")
    parser.add_argument("-a", "--multiplier", type=int, default=6, help="Affine multiplier a (default: 6)")
    parser.add_argument("-b", "--shift", type=int, default=0, help="Affine shift b (default: 0)")
    parser.add_argument("-m", "--mosaic", default="/014579AB/2368/", help="Mosaic string")
    args = parser.parse_args()

    info = analyze_singular_operator(args.ring, args.multiplier, args.shift)
    
    print("=================================================================")
    print(f" Non-Invertible / Singular Operator Audit: Z_{args.ring}")
    print(f" Transformation: x |-> {args.multiplier}x + {args.shift} (mod {args.ring})")
    print("=================================================================")
    print(f"Invertible:           {info['is_invertible']}")
    print(f"gcd(a, n):            gcd({args.multiplier}, {args.ring}) = {info['gcd']}")
    print(f"Kernel (az = 0):      {info['kernel']} (size {len(info['kernel'])})")
    print(f"Zero Divisors:        {info['zero_divisors']}")
    print(f"Image Subspace:       {info['image']} (size {info['image_size']} = n / gcd)")
    print("\nFiber Collisions (g-to-1 mappings):")
    for y, fib in sorted(info['fibers'].items()):
        print(f"  y = {y:2d} <- x in {fib}")

    # Parse sample mosaic
    parts = [p for p in args.mosaic.strip('/').split('/') if p]
    blocks = []
    for p in parts:
        blk = []
        for ch in p:
            if '0' <= ch <= '9': blk.append(int(ch))
            elif 'A' <= ch <= 'Z': blk.append(ord(ch) - ord('A') + 10)
        blocks.append(sorted(blk))
        
    hist, states, tau, c_attr = trace_mosaic_trajectory(blocks, args.ring, args.multiplier, args.shift)
    print("\nMosaic Orbit Trajectory:")
    print(f"Transient length (tau):        {tau} steps")
    print(f"Attractor cycle length (c):    {c_attr} steps")
    print(f"Total distinct states:         {len(states)} states")
    for idx, (h, s) in enumerate(zip(hist, states)):
        raw_lens = [len(b) for b in h]
        uniq_lens = [len(set(b)) for b in h]
        tag = ""
        if idx == 0: tag = " [Initial Canonical Mosaic]"
        elif idx == tau: tag = f" [Attractor Entry (Phase {tau})]"
        print(f"  Step {idx}: {s} (block vertex counts: {uniq_lens}, original was {raw_lens}){tag}")

if __name__ == "__main__":
    main()
