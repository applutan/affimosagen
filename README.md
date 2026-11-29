# `affimosagen`: Affine Mosaic Generator Studio

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Status: Production](https://img.shields.io/badge/status-production-brightgreen.svg)]()

**`affimosagen`** is an independent, publication-grade mathematical animation studio and command-line workbench for exploring affine transformations:

$$x \mapsto ax + b \pmod n$$

acting upon set partitions, pitch-class sets, and composition mosaics embedded in regular $n\text{-gon}$ lattices over cyclic rings $\mathbb{Z}_n$.

It produces clean, sober geometric video suites without cartoon characters, narrative rigs, or decorative overlays.

---

## Key Features

1. **Strict Legitimacy & Singular Zero-Divisor Auditing**:
   * **Invertible Automorphisms ($\gcd(a, n) = 1$)**: Validates unit status in $(\mathbb{Z}_n)^\times$, resolves the orbit cycle length $c$, and traces all periodic phases back to canonical $M_0$.
   * **Singular Endomorphisms ($\gcd(a, n) > 1$ or $a = 0$)**: Emits didactic algebraic diagnostics detailing $\ker(\mu_a)$, non-trivial zero divisors, image subspace $\mathrm{Im}(f)$, and fiber collision multiplicity ($g\text{-to-}1$). Prompts for interactive confirmation or accepts `--force` / `--ignore-warnings`.
2. **Trajectory Decomposition ($\tau + c_{\mathrm{attr}}$)**:
   * Accurately traces non-invertible orbits exhibiting a transient pre-period $\tau$ (collapse into the attractor subspace) followed by an attractor limit cycle $c_{\mathrm{attr}}$.
3. **Geometric Untangling & Settling**:
   * Continuous dilation morph maintains crossing chords during motion.
   * Smoothly untangles at arrival into canonical non-self-intersecting perimeter order.
   * Rests stationary for observation, accompanied by subtle acoustic chimes.
   * Collapsed blocks dynamically adapt: $\ge 3$ vertices form clean sub-polygons, 2 vertices form perimeter chords, and 1 vertex collapses to a single point with a glowing halo and multiplicity badges (`×mult`).
4. **Synchronised Sequential Clockwork Inspection (Video $k+2$)**:
   * Displays all $c$ orbit phases side-by-side in balanced multi-column grid layouts.
   * A precision red second-hand ticks in sequence at configurable tick rate (`tps`) through one complete $n\text{-cycle}$ ($n+1$ ticks: $0 \dots n-1 \to 0$), separated by respiration pauses.
   * Accurately identifies zero-divisor voids: unoccupied ambient vertices exterior to $\mathrm{Im}(f)$, highlighting multi-block collisions.
5. **Dual Coordinate Presentation Modes**:
   * **`clock`**: 0 at Zenith (top), clockwise indexing (standard musical pitch-class clock).
   * **`maths`**: 0 at positive $x\text{-axis}$ (right), anti-clockwise indexing (standard polar trigonometric plane).
6. **Templated LaTeXoid Titling**:
   * Dynamically formats video titles via `{n}`, `{a}`, `{b}`, `{k}`, `{c}`, `{op}`, `{p}`, `{pv}`, `{phase}`, `{mode}`, `{slash}`.

---

## The $k+2$ Video Suite

Given a $k\text{-part}$ mosaic $\mathcal{P} = \{P_1, \dots, P_k\}$ on $\mathbb{Z}_n$ and affine map $x \mapsto ax + b \pmod n$:

| Deliverable | Description | Duration |
| :--- | :--- | :--- |
| **Videos** $1 \dots k$ | Individual dilation of block $P_i$ across all $c$ stages in the ambient regular $n\text{-gon}$. Smoothly untangles at each arrival. Conforms to monograph chiral/achiral color conventions (Sapphire Blue for achiral, Rose Pink for chiral). | Identical across all $k$ |
| **Video** $k+1$ | Concurrent mosaic dilation of all $k$ blocks together in the same ambient $n\text{-gon}$. Displays collective dilation and block interactions. | Identical to Videos $1 \dots k$ |
| **Video** $k+2$ | Sequential Clockwork Inspection showing all $k$ partitions in their ambients across the $c$ dilation phases side-by-side, each with a ticking second hand and synthesized acoustic metronome clicks. | $c \times \left(\frac{n+1}{\mathrm{tps}} + \mathrm{pause}\right)$ |

---

## Mathematical Background

### 1. Pure Multipliers vs Full Affine Actions
In a cyclic ring $\mathbb{Z}_n$, pure multiplication $x \mapsto ax \pmod n$ with $\gcd(a, n) = 1$ forms the group of units $(\mathbb{Z}_n)^\times$. The maximum possible pure multiplier cycle length is strictly bounded by the Carmichael function $\lambda(n)$ (the exponent of the group of units).

For instance, in $\mathbb{Z}_{12}$:

$$(\mathbb{Z}_{12})^\times = \{1, 5, 7, 11\} \cong C_2 \times C_2$$

Because $a^2 \equiv 1 \pmod{12}$ for every unit, pure multiplication on $\mathbb{Z}_{12}$ **cannot** exceed cycle length $c = 2$.

However, the full affine group:

$$\mathrm{Aff}(\mathbb{Z}_n) = (\mathbb{Z}_n)^\times \ltimes \mathbb{Z}_n$$

incorporates affine shifts $x \mapsto ax + b \pmod n$. In $\mathbb{Z}_{12}$, elements of order $1, 2, 3, 4, 6, 12$ exist. For example, $x \mapsto 5x + 1 \pmod{12}$ acting on the 2-part Bebop mosaic yields a true **Tetramer** ($c = 4$):

$$\text{Phase 1} \to \text{Phase 2} \to \text{Phase 3} \to \text{Phase 4} \to \text{Phase 1}$$

### 2. Singular Operators & Zero Divisors
When $\gcd(a, n) = g > 1$ or $a = 0$, the operator $x \mapsto ax + b$ is a non-invertible endomorphism.
* **Kernel**: $\ker(\mu_a) = \{z \in \mathbb{Z}_n : az \equiv 0 \pmod n\}$ has cardinality $g$.
* **Zero Divisors**: Every non-zero $z \in \ker(\mu_a)$ is a zero divisor.
* **Image**: The image $\mathrm{Im}(f)$ has cardinality $n/g < n$, leaving $n(1 - 1/g)$ ambient vertices empty (zero-divisor voids).
* **Fiber Collisions**: Points differing by multiples of $n/g$ collide into the same vertex ($g\text{-to-}1$ collapse).
* **Attractors**: The orbit cannot return to the full partition $M_0$. It exhibits a transient collapse tail $\tau \ge 1$ into an attractor limit cycle of period $c_{\mathrm{attr}}$.

---

## Installation & Quickstart

`affimosagen` requires **Python 3.9+** and **FFmpeg** for video encoding. See [`INSTALL.md`](INSTALL.md) for detailed platform-specific prerequisites.

```bash
# 1. System prerequisites (Ubuntu / Debian / WSL2)
sudo apt update && sudo apt install -y python3 python3-pip ffmpeg

# 2. Clone repository & install Python packages
git clone https://github.com/applutan/affimosagen.git
cd affimosagen
pip install -r requirements.txt

# 3. Link executable to PATH
ln -sf $(pwd)/affimosagen.py ~/bin/affimosagen
```

---

## Command-Line Usage

```bash
# 1. Pure multiplier dimer (c = 2 on Z_12)
affimosagen --mosaic "/014579AB/2368/" -a 5 -b 0 -o media/bebop_dimer

# 2. Affine tetramer (c = 4 on Z_12)
affimosagen --mosaic "/014579AB/2368/" -a 5 -b 1 -o media/bebop_tetramer

# 3. Singular zero-divisor collapse (tau = 2, c_attr = 1 on Z_12)
affimosagen --mosaic "/014579AB/2368/" -a 6 -b 0 -o media/bebop_singular_a6 -f

# 4. Singular triangle attractor (tau = 1, c_attr = 3 on Z_12)
affimosagen --mosaic "/014579AB/2368/" -a 4 -b 1 -o media/bebop_singular_a4 -f

# 5. Nonagon cycle (c = 6 on Z_9) in maths coordinate mode
affimosagen --mosaic "/014/268/357/" -a 2 -o media/z9_nonagon --mode maths --color-mode chirality
```

### Manifest Script Grammar (`.mos`)

Rather than passing CLI flags, you can define declarative manifests:

```text
# bebop_tetramer.mos
RING            12
MOSAIC          /014579AB/2368/
MULTIPLIER      5
SHIFT           1
OUTPUT          media/bebop_tetramer

# Visual & Timing Configuration
MODE            clock
TPS             1.5
PAUSE           1.5
COLOR_MODE      auto

MORPH_DUR       2.0
SORT_DUR        0.8
HOLD_DUR        1.2
```

Run directly:
```bash
affimosagen examples/bebop_tetramer.mos
```

---

## Companion Tools

* [`tools/audit_zero_divisors.py`](tools/audit_zero_divisors.py): Audits fiber collisions, zero-divisor ideals, and orbit trajectories for singular maps on $\mathbb{Z}_n$.
* [`tools/audit_affine_cycles.py`](tools/audit_affine_cycles.py): Audits the unit group $(\mathbb{Z}_n)^\times$, Carmichael function $\lambda(n)$, and element orders in $\mathrm{Aff}(\mathbb{Z}_n)$.

---

## Author & Citation

* **Authors**: Gemma Knee & Antigra Vitti
* **Project**: Mosaicality & Polyhedral Atlas Research Suite
* **Date**: November 2026
