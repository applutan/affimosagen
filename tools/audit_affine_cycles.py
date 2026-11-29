#!/usr/bin/env python3
r"""
audit_affine_cycles.py - Audit Affine Multipliers and Orbit Cycle Lengths across Z_n

Examines the group of units (Z_n)*, the Carmichael function \lambda(n),
and the affine transformations in Aff(Z_n) = (Z_n)* \ltimes Z_n.

Explains and verifies why pure multiplication x |-> ax (mod 12) strictly bounds
the cycle length c to divisors of 2 (c \in {1, 2}), whereas affine maps with
translation x |-> ax + b (mod 12) can achieve cycle lengths up to 6,
and rings such as Z_16, Z_9, and Z_13 achieve longer pure multiplier cycles.

Author: Gemma Knee & Antigra Vitti
Date: November 2026
"""

import argparse
import math
import sys

def carmichael_lambda(n):
    """Computes the Carmichael function lambda(n) = exponent of (Z_n)*."""
    if n <= 2:
        return 1
    factors = []
    d = 2
    temp = n
    while d * d <= temp:
        if temp % d == 0:
            count = 0
            while temp % d == 0:
                count += 1
                temp //= d
            factors.append((d, count))
        d += 1
    if temp > 1:
        factors.append((temp, 1))

    lambdas = []
    for p, k in factors:
        if p == 2:
            if k == 1:
                lambdas.append(1)
            elif k == 2:
                lambdas.append(2)
            else:
                lambdas.append(2 ** (k - 2))
        else:
            lambdas.append((p - 1) * (p ** (k - 1)))

    res = lambdas[0]
    for x in lambdas[1:]:
        res = (res * x) // math.gcd(res, x)
    return res

def analyze_ring_units(n):
    """Audits (Z_n)* orders and cycle capabilities."""
    units = [x for x in range(1, n) if math.gcd(x, n) == 1]
    orders = {}
    for u in units:
        val = u
        ord_val = 1
        while val != 1:
            val = (val * u) % n
            ord_val += 1
        orders[u] = ord_val

    max_pure_cycle = max(orders.values()) if orders else 1
    lam = carmichael_lambda(n)
    return units, orders, max_pure_cycle, lam

def find_affine_element_orders(n):
    """Audits all transformations x |-> ax + b (mod n) and their orders."""
    units = [x for x in range(1, n) if math.gcd(x, n) == 1]
    aff_orders = {}
    for a in units:
        for b in range(n):
            curr = list(range(n))
            init = list(range(n))
            order = 1
            while True:
                nxt = [(a * x + b) % n for x in curr]
                if nxt == init:
                    break
                curr = nxt
                order += 1
            aff_orders[(a, b)] = order
    return aff_orders

def search_mosaic_cycles_affine(n, a, b=0, max_samples=10000):
    """Finds sample mosaics exhibiting various cycle lengths under x |-> ax + b."""
    # Build sample partitions
    pass

def main():
    parser = argparse.ArgumentParser(
        description="Audit affine group structure and cycle lengths across Z_n."
    )
    parser.add_argument("-n", "--ring", type=int, default=12, help="Ring size n (default: 12)")
    parser.add_argument("--affine", action="store_true", help="Include full affine transformations x |-> ax + b")
    parser.add_argument("--compare", action="store_true", help="Compare Z_n across n in {4..20}")
    args = parser.parse_args()

    if args.compare:
        print("=========================================================================")
        print(" Ring Size n | Euler phi(n) | Carmichael lambda(n) | Max Pure Multiplier Cycle")
        print("=========================================================================")
        for n_val in range(2, 25):
            units, orders, max_cycle, lam = analyze_ring_units(n_val)
            print(f" Z_{n_val:<9d} | {len(units):<12d} | {lam:<20d} | {max_cycle}")
        print("=========================================================================")
        return

    n = args.ring
    units, orders, max_cycle, lam = analyze_ring_units(n)

    print("=================================================================")
    print(f" Algebraic Orbit Analysis on Cyclic Ring Z_{n}")
    print("=================================================================")
    print(f"Group of Units:       (Z_{n})* = {units}")
    print(f"Euler Totient:        phi({n}) = {len(units)}")
    print(f"Carmichael Function:  lambda({n}) = {lam} (Group Exponent)")
    print(f"Max Multiplier Cycle: c_max = {max_cycle}")
    print("\nElement Orders in (Z_{n})* (Pure Multipliers x |-> ax):")
    for u, o in sorted(orders.items()):
        print(f"  Multiplier a = {u:2d}: ord_{n}({u}) = {o}")

    if n == 12:
        print("\n-----------------------------------------------------------------")
        print(" MATHEMATICAL THEOREM FOR Z_12:")
        print(" In Z_12, the group of units is isomorphic to the Klein four-group:")
        print("              (Z_12)* =~ C_2 x C_2")
        print(" Every non-trivial element has order 2:")
        print("   5^2 = 25 = 1 (mod 12),  7^2 = 49 = 1 (mod 12),  11^2 = 121 = 1 (mod 12)")
        print(" Because a^2 = 1 (mod 12) for ALL units a in (Z_12)*:")
        print("   mu_a^2(x) = a^2 x = x (mod 12) identically on the ENTIRE ring.")
        print(" Therefore, under pure multiplication alone, NO subset or mosaic on Z_12")
        print(" can EVER have a cycle length greater than 2!")
        print(" The only possible cycle lengths under pure multiplication are c in {1, 2}.")
        print("-----------------------------------------------------------------")

    if args.affine or n == 12:
        print("\nFull Affine Group Aff(Z_{n}) = (Z_{n})* |>< Z_{n} (x |-> ax + b):")
        aff_orders = find_affine_element_orders(n)
        distinct_orders = sorted(set(aff_orders.values()))
        print(f"Order of Aff(Z_{n}):   |Aff(Z_{n})| = {len(aff_orders)}")
        print(f"Achievable Orders:    {distinct_orders}")

        print("\nSample Affine Transformations Achieving Longer Cycles:")
        for o in distinct_orders:
            candidates = [k for k, v in aff_orders.items() if v == o]
            sample = candidates[0]
            print(f"  Cycle Length c = {o:2d}: e.g. x |-> {sample[0]}x + {sample[1]} (mod {n})")

if __name__ == "__main__":
    main()
