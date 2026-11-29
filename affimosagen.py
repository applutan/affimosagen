#!/usr/bin/env python3
r"""
affimosagen.py - Affine Mosaic Generator Studio (affimosagen)

An independent, publication-grade mathematical animation tool without cartoon characters
or narrative rigs. Produces clean, precise geometric animations on regular n-gon lattices:

Given a general k-part mosaic on Z_n, an affine multiplier a, and shift b (x |-> ax + b):
    1. Validates legitimacy: audits unit status in (Z_n)*. For singular operators (gcd(a, n) > 1
       or a = 0), emits didactic warnings detailing zero divisors, image subspace, and
       fiber collisions, prompting user confirmation or accepting --force / --ignore-warnings.
    2. Computes the orbit trajectory: transient pre-period tau and attractor cycle length c_attr
       under x |-> ax + b (mod n), yielding total stages c = tau + c_attr.
    3. Generates k+2 precision MP4 videos:
       - Videos 1..k: For each partition block P_i in the mosaic, dilates c times
         in the ambient n-gon back to its initial shape or into its attractor limit-cycle.
         Maintains continuous self-intersecting polygonality motion during dilation moves,
         then untangles at arrival into canonical non-self-intersecting perimeter form.
         Conforms to the chiral/achiral colour convention (achiral = Sapphire Blue, chiral = Rose Pink).
         Supports zero-divisor collapses into lower-dimensional polygons, chords, or single points
         with multiplicity indicators.
       - Video k+1: Concurrent sequence of the c dilations of ALL k partitions
         together in the same ambient n-gon (same duration).
       - Video k+2: Clockwork inspection showing all k partitions in their ambients
         for each of the c dilation phases side-by-side; a precision red second-hand
         ticks in sequence at a configurable rate (default 1.0 tps) through one complete
         n-cycle (including the extra return to 0), separated by configurable pauses
         between circuits. Supports zero-divisor voids and multi-block collision highlights.
    4. Supports presentation modes:
       - 'clock': 0 at Zenith (top), clockwise indexing.
       - 'maths': 0 at positive x-axis (right), anti-clockwise indexing.
    5. Supports LaTeX-compatible templated titling with placeholder codes:
       {n}, {a}, {b}, {k}, {c}, {op}, {p}, {pv}, {phase}, {mode}, {slash}.
    6. All parameters are fully configurable directly via command-line arguments (CLArgs)
       and/or manifest configuration scripts.

Author: Gemma Knee & Antigra Vitti
Date: November 2026
"""

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
import numpy as np

os.environ["MPLCONFIGDIR"] = "/tmp/matplotlib_cache"
os.makedirs("/tmp/matplotlib_cache", exist_ok=True)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, FancyBboxPatch

# =========================================================================
#  COLOR PALETTES & CHIRALITY CONVENTIONS
# =========================================================================

# Standard distinct palette for multi-block mosaics (Dark Theme optimized)
DEFAULT_DISTINCT_PALETTE = [
    {"fill": "#3B82F6", "edge": "#60A5FA", "name": "Sapphire Blue"},
    {"fill": "#F59E0B", "edge": "#FBBF24", "name": "Amber Gold"},
    {"fill": "#10B981", "edge": "#34D399", "name": "Emerald"},
    {"fill": "#8B5CF6", "edge": "#A78BFA", "name": "Violet"},
    {"fill": "#EC4899", "edge": "#F472B6", "name": "Rose"},
    {"fill": "#06B6D4", "edge": "#22D3EE", "name": "Cyan"},
    {"fill": "#84CC16", "edge": "#A3E635", "name": "Lime"},
    {"fill": "#E11D48", "edge": "#FB7185", "name": "Crimson"},
]

# Monograph chiral / achiral color conventions (allmosatlas / polyatlas)
DEFAULT_ACHIRAL_PALETTE = {"fill": "#2563EB", "edge": "#60A5FA", "name": "Sapphire Blue (Achiral)"}
DEFAULT_CHIRAL_PALETTE  = {"fill": "#E11D48", "edge": "#FB7185", "name": "Rose Pink (Chiral)"}

def is_block_achiral(blk, n):
    """
    Determines if block blk in Z_n possesses reflectional symmetry in D_n.
    A block is achiral if there exists j in {0, ..., n-1} such that
    reflection x |-> (j - x) mod n maps the block to itself.
    Otherwise it is chiral.
    """
    s_blk = set(blk)
    for j in range(n):
        if {(j - x) % n for x in blk} == s_blk:
            return True
    return False

def format_vertex_label(v):
    """Format vertex number as clean Base-36 glyph."""
    if v < 10:
        return str(v)
    elif v < 36:
        return chr(ord('A') + v - 10)
    return str(v)

def format_mosaic_slash(blocks, n=None):
    """Format mosaic partition blocks into clean Base-36 slash notation."""
    parts = []
    for blk in blocks:
        parts.append("".join(format_vertex_label(v) for v in sorted(list(set(blk)))))
    return "/" + "/".join(parts) + "/"

def format_title_template(template, n, a, k, c, b=0, p=None, pv=None, s=None, slash=None, mode=None):
    """Substitutes placeholder codes in title template."""
    b_norm = b % n
    if b_norm == 0:
        op_str = f"\\mu_{{{a}}}"
    else:
        op_str = f"x \\mapsto {a}x + {b_norm}"

    replacements = {
        "{n}": str(n),
        "{a}": str(a),
        "{b}": str(b_norm),
        "{k}": str(k),
        "{c}": str(c),
        "{op}": op_str,
        "{p}": str(p) if p is not None else "",
        "{pi}": str(p) if p is not None else "",
        "{pv}": str(pv) if pv is not None else "",
        "{s}": str(s) if s is not None else "",
        "{phase}": str(s) if s is not None else "",
        "{slash}": str(slash) if slash is not None else "",
        "{mode}": str(mode) if mode is not None else "",
    }
    res = template
    for key, val in replacements.items():
        res = res.replace(key, val)
    return res

# Default LaTeXoid Titles
DEFAULT_TITLE_BLOCK = "Partition Dilation: Block $P_{{p}}$ ({pv} Vertices) under ${op}$ on $\\mathbb{{Z}}_{{n}}$"
DEFAULT_TITLE_MOSAIC = "Mosaic Galois Dilation: $\\mathbb{{Z}}_{{n}}$ ({k} Blocks) under ${op}$"
DEFAULT_TITLE_CLOCK = "Clockwork Inspection: Cycle of {c} Phases on $\\mathbb{{Z}}_{{n}}$ (${op}$)"

# =========================================================================
#  COORDINATE GEOMETRY & ORIENTATION MODES
# =========================================================================

def get_vertex_angle_deg(v, n, mode="clock"):
    """
    Returns angle in degrees for vertex v on Z_n:
    - 'clock': 0 at Zenith (90 deg), clockwise: 90 - v * (360 / n)
    - 'maths': 0 at positive x-axis (0 deg), anti-clockwise: 0 + v * (360 / n)
    """
    step_deg = 360.0 / n
    if mode == "maths":
        return v * step_deg
    else:  # "clock"
        return 90.0 - v * step_deg

def get_vertex_coords(v, n, xc, yc, R, mode="clock"):
    """Returns (x, y) coordinates for vertex v in ambient regular n-gon."""
    ang_rad = math.radians(get_vertex_angle_deg(v, n, mode=mode))
    return xc + R * math.cos(ang_rad), yc + R * math.sin(ang_rad)

# =========================================================================
#  PARSING & VALIDATION
# =========================================================================

def parse_mosaic_input(raw_str):
    """
    Parses a general k-part mosaic from Base-36 slash notation,
    set of subsets {{0,1,4},...}, or comma/hyphenated tokens.
    """
    s = raw_str.strip()
    if s.startswith('{') and s.endswith('}'):
        blocks = []
        for b in re.findall(r'\{([^}]+)\}', s):
            blocks.append(sorted([int(x.strip()) for x in b.split(',') if x.strip()]))
        return blocks

    parts = [p for p in s.strip('/').split('/') if p]
    blocks = []
    for p in parts:
        blk = []
        if '-' in p or ' ' in p or ',' in p:
            tokens = re.split(r'[-,\s]+', p)
            blk = [int(t) for t in tokens if t]
        else:
            for ch in p:
                if '0' <= ch <= '9':
                    blk.append(int(ch))
                elif 'a' <= ch <= 'z':
                    blk.append(ord(ch) - ord('a') + 10)
                elif 'A' <= ch <= 'Z':
                    blk.append(ord(ch) - ord('A') + 10)
                else:
                    raise ValueError(f"Invalid character '{ch}' in mosaic string.")
        blocks.append(sorted(blk))
    return blocks

def parse_mosaic_file(filepath):
    """Parses a sober mosaic script manifest file."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    lines = content.splitlines()
    data = {
        "mosaic_raw": None, "multiplier": None, "shift": 0, "output": None, "fps": 30, "explicit_n": None,
        "mode": "clock", "tick_rate": 1.0, "inter_clock_pause": 2.0, "color_mode": "auto",
        "achiral_color": None, "chiral_color": None, "colors": None,
        "title_block": None, "title_mosaic": None, "title_clock": None,
        "morph_dur": 2.4, "sort_dur": 0.8, "hold_dur": 1.2, "intro_dur": 1.0, "outro_dur": 1.5,
        "ignore_warnings": False, "steps": None
    }
    for line in lines:
        line_clean = line.split('#')[0].strip()
        if not line_clean:
            continue
        tokens = line_clean.split(None, 1)
        if len(tokens) == 2:
            k, v = tokens[0].upper().rstrip(':'), tokens[1].strip()
            if k in ["MOSAIC", "PARTITION"]:
                data["mosaic_raw"] = v
            elif k in ["MULTIPLIER", "A"]:
                data["multiplier"] = int(v)
            elif k in ["SHIFT", "B", "OFFSET", "TRANSLATION"]:
                data["shift"] = int(v)
            elif k in ["RING", "N", "AMBIENT"]:
                data["explicit_n"] = int(v)
            elif k in ["OUTPUT", "TARGET", "NAME"]:
                data["output"] = v
            elif k == "FPS":
                data["fps"] = int(v)
            elif k in ["MODE", "ORIENTATION"]:
                data["mode"] = v.lower()
            elif k in ["TICK_RATE", "TPS", "TICKRATE"]:
                data["tick_rate"] = float(v)
            elif k in ["INTER_CLOCK_PAUSE", "PAUSE", "CIRCUIT_PAUSE"]:
                data["inter_clock_pause"] = float(v)
            elif k in ["COLOR_MODE", "COLOUR_MODE"]:
                data["color_mode"] = v.lower()
            elif k in ["ACHIRAL_COLOR", "ACHIRAL_COLOUR"]:
                data["achiral_color"] = v
            elif k in ["CHIRAL_COLOR", "CHIRAL_COLOUR"]:
                data["chiral_color"] = v
            elif k in ["COLORS", "COLOURS", "PALETTE"]:
                parts = [c.strip().strip("'\"") for c in re.split(r'[,;\s]+', v) if c.strip().strip("'\"")]
                data["colors"] = parts
            elif k in ["MORPH_DUR", "MORPH_DURATION"]:
                data["morph_dur"] = float(v)
            elif k in ["SORT_DUR", "SORT_DURATION", "UNTANGLE_DUR"]:
                data["sort_dur"] = float(v)
            elif k in ["HOLD_DUR", "HOLD_DURATION", "REST_DUR"]:
                data["hold_dur"] = float(v)
            elif k in ["INTRO_DUR", "INTRO_DURATION"]:
                data["intro_dur"] = float(v)
            elif k in ["OUTRO_DUR", "OUTRO_DURATION"]:
                data["outro_dur"] = float(v)
            elif k in ["TITLE_BLOCK", "TITLE_PART"]:
                data["title_block"] = v.strip("'\"")
            elif k in ["TITLE_MOSAIC", "TITLE_ALL"]:
                data["title_mosaic"] = v.strip("'\"")
            elif k in ["TITLE_CLOCK", "TITLE_CLOCKWORK", "TITLE_INSPECTION"]:
                data["title_clock"] = v.strip("'\"")
            elif k in ["IGNORE_WARNINGS", "ALLOW_SINGULAR", "FORCE", "ALLOW_ILLEGAL"]:
                data["ignore_warnings"] = (v.lower() in ["1", "true", "yes", "on"])
            elif k in ["STEPS", "STAGES", "PHASES", "CYCLES"]:
                data["steps"] = int(v)

    if not data["mosaic_raw"]:
        raise ValueError("Script missing required 'MOSAIC' or 'PARTITION' directive.")
    if data["multiplier"] is None:
        raise ValueError("Script missing required 'MULTIPLIER' directive.")
    return data

def validate_and_resolve(mosaic_blocks, multiplier, shift=0, explicit_n=None,
                         ignore_warnings=False, explicit_steps=None):
    """
    Validates the mosaic, deduces n, audits multiplier legitimacy / singularity,
    emits didactic warnings if gcd(a, n) != 1 (prompting user or accepting ignore_warnings),
    and computes the orbit trajectory (transient tau and attractor c_attr) under x |-> ax + b (mod n).
    """
    all_elements = [x for b in mosaic_blocks for x in b]
    if explicit_n is not None:
        n = explicit_n
    else:
        n = max(all_elements) + 1 if all_elements else 12

    # Check partition validity
    if sorted(all_elements) != list(range(n)):
        missing = set(range(n)) - set(all_elements)
        duplicates = len(all_elements) - len(set(all_elements))
        if duplicates > 0:
            raise ValueError(f"Invalid partition on Z_{n}: blocks contain duplicate elements.")
        if missing:
            raise ValueError(f"Incomplete partition on Z_{n}: missing elements {sorted(missing)}.")

    # Deduce set of legitimate affine multipliers
    legit_multipliers = [x for x in range(1, n) if math.gcd(x, n) == 1]

    # Verify legitimacy of chosen multiplier
    g = math.gcd(multiplier, n)
    is_singular = (g != 1 or multiplier == 0)

    orbit_meta = {
        "is_singular": is_singular,
        "gcd": g,
        "kernel": [],
        "zero_divisors": [],
        "image": [],
        "tau": 0,
        "c_attr": 1
    }

    if is_singular:
        kernel = [z for z in range(n) if (multiplier * z) % n == 0]
        zero_divisors = [z for z in kernel if z != 0]
        image = sorted(list(set((multiplier * x + shift) % n for x in range(n))))
        orbit_meta["kernel"] = kernel
        orbit_meta["zero_divisors"] = zero_divisors
        orbit_meta["image"] = image

        print("\n" + "=" * 68)
        print(" DIDACTIC WARNING: SINGULAR / ZERO-DIVISOR AFFINE OPERATOR")
        print("=" * 68)
        print(f"Multiplier a = {multiplier} is NOT coprime to ambient ring Z_{n}:")
        print(f"  gcd({multiplier}, {n}) = {g} != 1")
        print("\nAlgebraic Structure & Endomorphism Properties:")
        print(f"  • Kernel ker(\\mu_{{{multiplier}}}):       {kernel} (cardinality {len(kernel)})")
        print(f"  • Non-trivial Zero Divisors: {zero_divisors if zero_divisors else 'None (a = 0)'}")
        print(f"  • Image Subspace Im(f):      {image} (cardinality {len(image)} = {n}/{g})")
        print(f"  • Fiber Collision Multiplicity: {g}-to-1 collapse on every image vertex")
        print("\nGeometric & Dynamical Consequences:")
        print(f"  1. Vertex Collisions: Vertices differing by multiples of {n//g if g > 0 else 0} collide.")
        print(f"  2. Polygon Collapse: Inscribed polygons collapse into lower-dimensional")
        print(f"     shapes, chords, or single points.")
        print(f"  3. Non-Disjoint Blocks: Partition blocks overlap; {n - len(image)} ambient vertices")
        print(f"     remain unoccupied (zero-divisor void).")
        print(f"  4. Orbit Trajectory: Orbit cannot return to canonical M_0; it exhibits a")
        print(f"     transient collapse tail (tau) and enters an attractor cycle (c_attr).")
        print("=" * 68)

        if not ignore_warnings:
            if sys.stdin.isatty():
                try:
                    ans = input("\nProceed with singular/zero-divisor transformation anyway? [y/N]: ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    print("\nAborted.")
                    sys.exit(0)
                if ans not in ['y', 'yes']:
                    print("Aborted by user.")
                    sys.exit(0)
                print("[User confirmed: proceeding with singular transformation for didactic exploration]\n")
            else:
                raise ValueError(
                    f"ILLEGITIMATE MULTIPLIER (Singular / Zero-Divisor): a = {multiplier} has gcd({multiplier}, {n}) = {g} != 1.\n"
                    f"The operator x |-> {multiplier}x + {shift} (mod {n}) causes zero-divisor collapse.\n"
                    f"To proceed for didactic exploration in non-interactive mode, pass --ignore-warnings (or -f)."
                )
        else:
            print("[--ignore-warnings enabled: proceeding with singular transformation for didactic exploration]\n")

    b = shift % n

    # Compute affine-mosaic orbit trajectory under x |-> ax + b (mod n)
    def norm_mosaic(m):
        return tuple(sorted(tuple(sorted(set(blk))) for blk in m))

    phases = [mosaic_blocks]
    state_history = [norm_mosaic(mosaic_blocks)]
    curr = mosaic_blocks

    transient_len = 0
    attractor_period = 1

    max_iter = explicit_steps if explicit_steps is not None else 250

    for step in range(1, max_iter + 1):
        nxt = []
        for blk in curr:
            nxt.append([(x * multiplier + b) % n for x in blk])
        phases.append(nxt)
        ns = norm_mosaic(nxt)

        if explicit_steps is None:
            if ns in state_history:
                prev_idx = state_history.index(ns)
                transient_len = prev_idx
                attractor_period = step - prev_idx
                break
        state_history.append(ns)
        curr = nxt

    c = len(phases) - 1
    orbit_meta["tau"] = transient_len
    orbit_meta["c_attr"] = attractor_period
    return n, legit_multipliers, c, phases, orbit_meta

def smoothstep(p):
    p = np.clip(p, 0.0, 1.0)
    return p * p * (3.0 - 2.0 * p)

def synthesize_click(dur=0.030, f_click=2400, sample_rate=44100):
    """Clean acoustic metronome click."""
    t = np.linspace(0, dur, int(sample_rate * dur), endpoint=False)
    decay = np.exp(-t * 220)
    sig = (np.sin(2 * np.pi * f_click * t) + 0.5 * np.sin(2 * np.pi * 3600 * t)) * decay * 0.7
    return sig.astype(np.float32)

def synthesize_chime(dur=1.8, f_chime=880.0, sample_rate=44100):
    """Subtle harmonic chime for stage lock-in."""
    t = np.linspace(0, dur, int(sample_rate * dur), endpoint=False)
    sig = (np.sin(2 * np.pi * f_chime * t) * np.exp(-t * 3.5) * 0.4 +
           0.5 * np.sin(2 * np.pi * f_chime * 1.5 * t) * np.exp(-t * 5.0) * 0.3)
    return sig.astype(np.float32)

# =========================================================================
#  VIDEOS 1..k AND k+1: SOBER DILATION RENDERER
# =========================================================================

def render_sober_dilation_video(phases, active_block_indices, n, a, c, output_path,
                                b=0, fps=30, mode="clock", color_mode="auto",
                                achiral_color=None, chiral_color=None, custom_colors=None,
                                title_template=None, morph_dur=2.4, sort_dur=0.8,
                                hold_dur=1.2, intro_dur=1.0, outro_dur=1.5,
                                orbit_meta=None):
    """
    Renders c continuous dilations of the selected block(s) in the ambient n-gon.
    During each dilation move, continuous self-intersecting polygonality motion is maintained.
    At arrival, the polygon smoothly untangles / sorts itself out into non-self-intersecting
    perimeter order and sits quietly to allow clear observation.
    Supports singular zero-divisor operators with vertex collisions and polygon collapses.
    All k+1 dilation videos share the exact same duration.
    """
    is_mosaic_all = (len(active_block_indices) == len(phases[0]))
    k_total = len(phases[0])
    b_norm = b % n

    orbit_meta = orbit_meta or {"is_singular": False, "tau": 0, "c_attr": c, "gcd": 1}
    is_singular = orbit_meta.get("is_singular", False)
    tau = orbit_meta.get("tau", 0)
    c_attr = orbit_meta.get("c_attr", c)

    # Color configurations
    achiral_meta = {"fill": achiral_color or DEFAULT_ACHIRAL_PALETTE["fill"],
                    "edge": achiral_color or DEFAULT_ACHIRAL_PALETTE["edge"],
                    "name": "Achiral"}
    chiral_meta  = {"fill": chiral_color or DEFAULT_CHIRAL_PALETTE["fill"],
                    "edge": chiral_color or DEFAULT_CHIRAL_PALETTE["edge"],
                    "name": "Chiral"}

    palette = list(DEFAULT_DISTINCT_PALETTE)
    if custom_colors:
        palette = [{"fill": col, "edge": col, "name": f"Color {i+1}"} for i, col in enumerate(custom_colors)]

    stage_dur = morph_dur + sort_dur + hold_dur
    total_duration = intro_dur + c * stage_dur + outro_dur
    total_frames = int(total_duration * fps)

    # Audio synthesis: subtle chimes at the moment the polygon settles into non-self-intersecting form
    sample_rate = 44100
    n_samples = int(total_duration * sample_rate)
    audio = np.zeros(n_samples, dtype=np.float32)

    def add_sound(sec, snd):
        i0 = int(sec * sample_rate)
        i1 = min(i0 + len(snd), len(audio))
        if i0 < len(audio):
            audio[i0:i1] += snd[:i1 - i0]

    chime_freqs = [523.25, 659.25, 783.99, 1046.50, 1318.51]
    curr_t = intro_dur
    for s in range(c):
        arrival_t = curr_t + morph_dur + sort_dur
        freq = chime_freqs[s % len(chime_freqs)]
        add_sound(arrival_t, synthesize_chime(1.5, freq))
        curr_t += stage_dur

    temp_dir = tempfile.mkdtemp(prefix="affimos_dil_")
    wav_path = os.path.join(temp_dir, "audio.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        int16_snd = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        wf.writeframes(int16_snd.tobytes())

    # Regular n-gon coordinates
    xc, yc, R = 8.0, 4.35, 3.05
    coords = [get_vertex_coords(i, n, xc, yc, R, mode=mode) for i in range(n)]

    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    frame_fmt = os.path.join(temp_dir, "frame_%05d.png")

    for f_idx in range(total_frames):
        t_sec = f_idx / fps
        ax.clear()
        ax.set_xlim(0, 16)
        ax.set_ylim(0, 9)
        ax.axis("off")

        # Determine stage timing and sub-phase
        if t_sec < intro_dur:
            s_idx = 0
            sub_phase = "intro"
            factor = 1.0
            shift_val = 0.0
            sort_prog = 1.0
        else:
            rel = t_sec - intro_dur
            s_idx = int(rel // stage_dur)
            if s_idx >= c:
                s_idx = c - 1
                sub_phase = "complete"
                factor = float(a)
                shift_val = float(b_norm)
                sort_prog = 1.0
            else:
                t_in_s = rel - s_idx * stage_dur
                if t_in_s < morph_dur:
                    sub_phase = "morph"
                    p_morph = t_in_s / morph_dur
                    s_norm = smoothstep(p_morph)
                    factor = 1.0 + (a - 1.0) * s_norm
                    shift_val = b_norm * s_norm
                    sort_prog = 0.0
                elif t_in_s < morph_dur + sort_dur:
                    sub_phase = "sort"
                    p_sort = (t_in_s - morph_dur) / sort_dur
                    factor = float(a)
                    shift_val = float(b_norm)
                    sort_prog = smoothstep(p_sort)
                else:
                    sub_phase = "hold"
                    factor = float(a)
                    shift_val = float(b_norm)
                    sort_prog = 1.0

        current_phase_mosaic = phases[s_idx]

        # Background
        ax.fill_between([0, 16], 0, 9, color="#0B0F19")
        ax.add_patch(Circle((xc, yc), R, fill=False, edgecolor="#1E293B", lw=1.2, zorder=1))

        # Ambient Regular n-gon Wireframe
        wire = Polygon(coords, fill=False, edgecolor="#334155", lw=1.6, ls="--", zorder=2)
        ax.add_patch(wire)

        # Perimeter Vertices & Crisp Base-36 Glyphs
        for i, (vx, vy) in enumerate(coords):
            is_origin = (i == 0)
            dot_col = "#EF4444" if is_origin else "#64748B"
            dot_sz = 5.5 if is_origin else 4.0
            ax.plot(vx, vy, "o", color=dot_col, ms=dot_sz, zorder=3)

            ang_deg = get_vertex_angle_deg(i, n, mode=mode)
            ang_rad = math.radians(ang_deg)
            tx = xc + (R + 0.38) * math.cos(ang_rad)
            ty = yc + (R + 0.38) * math.sin(ang_rad)
            lbl_weight = "bold" if is_origin else "normal"
            lbl_col = "#EF4444" if is_origin else "#94A3B8"
            ax.text(tx, ty, format_vertex_label(i), ha="center", va="center",
                    fontsize=9.5, fontweight=lbl_weight, color=lbl_col, zorder=3)

        # Draw Inscribed Polygons
        for b_idx in active_block_indices:
            achiral = is_block_achiral(phases[0][b_idx], n)
            if is_mosaic_all:
                if color_mode == "chirality":
                    color_meta = achiral_meta if achiral else chiral_meta
                else:
                    color_meta = palette[b_idx % len(palette)]
            else:
                if color_mode == "distinct":
                    color_meta = palette[b_idx % len(palette)]
                else:
                    color_meta = achiral_meta if achiral else chiral_meta

            blk = current_phase_mosaic[b_idx]
            m = len(blk)

            if sub_phase == "intro":
                settled_blk = sorted(list(set(blk)))
                if len(settled_blk) >= 3:
                    poly_pts = [get_vertex_coords(v, n, xc, yc, R, mode=mode) for v in settled_blk]
                    poly = Polygon(poly_pts, closed=True, facecolor=color_meta["fill"], alpha=0.35,
                                   edgecolor=color_meta["edge"], lw=2.4, zorder=4)
                    ax.add_patch(poly)
                elif len(settled_blk) == 2:
                    p0 = get_vertex_coords(settled_blk[0], n, xc, yc, R, mode=mode)
                    p1 = get_vertex_coords(settled_blk[1], n, xc, yc, R, mode=mode)
                    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color_meta["edge"], lw=3.2, zorder=4)
                elif len(settled_blk) == 1:
                    p0 = get_vertex_coords(settled_blk[0], n, xc, yc, R, mode=mode)
                    ax.add_patch(Circle(p0, 0.35, fill=True, facecolor=color_meta["fill"], alpha=0.45, edgecolor=color_meta["edge"], lw=2.0, zorder=4))
                    ax.add_patch(Circle(p0, 0.55, fill=False, edgecolor=color_meta["edge"], lw=1.5, ls=":", alpha=0.7, zorder=4))

                for v in settled_blk:
                    px, py = get_vertex_coords(v, n, xc, yc, R, mode=mode)
                    if is_mosaic_all:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=10.5, mew=2.2, zorder=5)
                    else:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=14.0, mew=2.4, zorder=5)
                        ax.text(px, py, format_vertex_label(int(v)), ha="center", va="center",
                                fontsize=8.5, fontweight="bold", color="#0F172A", zorder=6)

            elif sub_phase == "morph":
                u_vals = [(v * factor + shift_val) % float(n) for v in blk]
                poly_pts = [get_vertex_coords(u, n, xc, yc, R, mode=mode) for u in u_vals]
                poly = Polygon(poly_pts, closed=True, facecolor=color_meta["fill"], alpha=0.35,
                               edgecolor=color_meta["edge"], lw=2.4, zorder=4)
                ax.add_patch(poly)

                for (px, py), v_val in zip(poly_pts, blk):
                    if is_mosaic_all:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=10.5, mew=2.2, zorder=5)
                    else:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=14.0, mew=2.4, zorder=5)
                        ax.text(px, py, format_vertex_label(int(v_val)), ha="center", va="center",
                                fontsize=8.5, fontweight="bold", color="#0F172A", zorder=6)

            elif sub_phase == "sort":
                v_arrival = [(v * a + b_norm) % n for v in blk]
                pts_arrival = [get_vertex_coords(u, n, xc, yc, R, mode=mode) for u in v_arrival]

                v_sorted = sorted(v_arrival)
                pts_sorted = [get_vertex_coords(w, n, xc, yc, R, mode=mode) for w in v_sorted]

                poly_pts = []
                for k_pt in range(m):
                    interp_x = (1.0 - sort_prog) * pts_arrival[k_pt][0] + sort_prog * pts_sorted[k_pt][0]
                    interp_y = (1.0 - sort_prog) * pts_arrival[k_pt][1] + sort_prog * pts_sorted[k_pt][1]
                    poly_pts.append((interp_x, interp_y))

                poly = Polygon(poly_pts, closed=True, facecolor=color_meta["fill"], alpha=0.35,
                               edgecolor=color_meta["edge"], lw=2.4, zorder=4)
                ax.add_patch(poly)

                for (px, py), v_val in zip(pts_sorted, v_sorted):
                    if is_mosaic_all:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=10.5, mew=2.2, zorder=5)
                    else:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=14.0, mew=2.4, zorder=5)
                        ax.text(px, py, format_vertex_label(int(v_val)), ha="center", va="center",
                                fontsize=8.5, fontweight="bold", color="#0F172A", zorder=6)

            else:  # "complete" or "hold"
                target_blk = phases[min(s_idx + 1, c)][b_idx] if sub_phase == "hold" else phases[c][b_idx]
                unique_v = sorted(list(set(target_blk)))
                if len(unique_v) >= 3:
                    poly_pts = [get_vertex_coords(v, n, xc, yc, R, mode=mode) for v in unique_v]
                    poly = Polygon(poly_pts, closed=True, facecolor=color_meta["fill"], alpha=0.35,
                                   edgecolor=color_meta["edge"], lw=2.4, zorder=4)
                    ax.add_patch(poly)
                elif len(unique_v) == 2:
                    p0 = get_vertex_coords(unique_v[0], n, xc, yc, R, mode=mode)
                    p1 = get_vertex_coords(unique_v[1], n, xc, yc, R, mode=mode)
                    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color_meta["edge"], lw=3.2, zorder=4)
                elif len(unique_v) == 1:
                    p0 = get_vertex_coords(unique_v[0], n, xc, yc, R, mode=mode)
                    ax.add_patch(Circle(p0, 0.35, fill=True, facecolor=color_meta["fill"], alpha=0.45, edgecolor=color_meta["edge"], lw=2.0, zorder=4))
                    ax.add_patch(Circle(p0, 0.55, fill=False, edgecolor=color_meta["edge"], lw=1.5, ls=":", alpha=0.7, zorder=4))

                for v in unique_v:
                    mult = target_blk.count(v)
                    px, py = get_vertex_coords(v, n, xc, yc, R, mode=mode)
                    if is_mosaic_all:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=10.5, mew=2.2, zorder=5)
                    else:
                        ax.plot(px, py, "o", mfc="#FFFFFF", mec=color_meta["edge"], ms=14.0, mew=2.4, zorder=5)
                        ax.text(px, py, format_vertex_label(int(v)), ha="center", va="center",
                                fontsize=8.5, fontweight="bold", color="#0F172A", zorder=6)
                        if mult > 1:
                            ax.plot(px, py, "o", mfc="none", mec="#EF4444", ms=20.0, mew=1.5, ls="--", zorder=5)
                            ang_rad = math.radians(get_vertex_angle_deg(v, n, mode=mode))
                            badge_x = px - 0.45 * math.cos(ang_rad)
                            badge_y = py - 0.45 * math.sin(ang_rad)
                            ax.text(badge_x, badge_y, f"×{mult}", ha="center", va="center",
                                    fontsize=7.5, fontweight="bold", color="#F59E0B",
                                    bbox=dict(boxstyle="round,pad=0.15", facecolor="#0F172A", edgecolor="#F59E0B", lw=0.9), zorder=7)

        # Header Typography
        if is_mosaic_all:
            tmpl = title_template if title_template else DEFAULT_TITLE_MOSAIC
            title_text = format_title_template(tmpl, n=n, a=a, k=k_total, c=c, b=b_norm, mode=mode)
        else:
            b_num = active_block_indices[0] + 1
            b_size = len(phases[0][active_block_indices[0]])
            tmpl = title_template if title_template else DEFAULT_TITLE_BLOCK
            title_text = format_title_template(tmpl, n=n, a=a, k=k_total, c=c, b=b_norm, p=b_num, pv=b_size, mode=mode)

        ax.text(8.0, 8.52, title_text, ha="center", va="center",
                fontsize=14.0, fontweight="bold", color="#F8FAFC")

        # Status Subtitle
        if b_norm == 0:
            op_disp = f"\\times {factor:.2f}"
            op_done = f"\\times {a}"
        else:
            op_disp = f"{factor:.2f}x + {shift_val:.2f}"
            op_done = f"{a}x + {b_norm}"

        if is_singular:
            if sub_phase == "intro":
                sub_text = "Phase 0: Canonical Initial Configuration (Full Partition)"
            elif sub_phase == "complete":
                sub_text = f"Singular Orbit Trajectory Complete ({c} Stages: Transient $\\tau = {tau}$, Attractor $c_{{attr}} = {c_attr}$)"
            else:
                stage_num = s_idx + 1
                if stage_num <= tau:
                    stage_label = f"Transient Collapse $\\tau_{{{stage_num}}}$"
                else:
                    attr_num = stage_num - tau
                    stage_label = f"Attractor Cycle Step {attr_num}/{c_attr}"

                if sub_phase == "morph":
                    sub_text = f"Stage {stage_num}/{c} [{stage_label}]: Continuous Affine Morph (${op_disp}$) [Zero-Divisor Collapse]"
                elif sub_phase == "sort":
                    sub_text = f"Stage {stage_num}/{c} [{stage_label}]: Untangling Chords $\\to$ Canonical Non-Self-Intersecting Form"
                else:  # "hold"
                    sub_text = f"Stage {stage_num}/{c} [{stage_label}]: Step (${op_done}$) Complete [Observation Rest]"
        else:
            if sub_phase == "intro":
                sub_text = "Phase 0: Canonical Initial Configuration"
            elif sub_phase == "complete":
                sub_text = f"Affine Orbit Complete: Returned to Initial State (Cycle Length $c = {c}$)"
            elif sub_phase == "morph":
                sub_text = f"Phase {s_idx + 1}/{c}: Continuous Affine Morph (${op_disp}$) [Self-Intersecting]"
            elif sub_phase == "sort":
                sub_text = f"Phase {s_idx + 1}/{c}: Untangling Chords $\\to$ Canonical Non-Self-Intersecting Form"
            else:  # "hold"
                sub_text = f"Phase {s_idx + 1}/{c}: Step (${op_done}$) Complete [Non-Self-Intersecting Rest]"

        ax.text(8.0, 8.12, sub_text, ha="center", va="center", fontsize=11.0, color="#94A3B8")

        # Bottom Metadata Badges
        lx = 1.5
        for b_idx in active_block_indices:
            achiral = is_block_achiral(phases[0][b_idx], n)
            if is_mosaic_all and color_mode != "chirality":
                color_meta = palette[b_idx % len(palette)]
            else:
                color_meta = achiral_meta if achiral else chiral_meta

            orig_len = len(phases[0][b_idx])
            if sub_phase in ["intro", "morph"]:
                curr_blk = current_phase_mosaic[b_idx]
            else:
                curr_blk = phases[min(s_idx + 1, c)][b_idx]
            curr_len = len(set(curr_blk))

            chirality_tag = "Achiral" if achiral else "Chiral"
            if curr_len < orig_len:
                badge_text = f"P{b_idx+1}: {curr_len}v [COLLAPSED from {orig_len}v]"
            else:
                badge_text = f"P{b_idx+1}: {curr_len}v [{chirality_tag}]"

            ax.text(lx, 0.40, badge_text, ha="left", va="center",
                    fontsize=9.0, fontweight="bold", color=color_meta["edge"],
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#1E293B", edgecolor=color_meta["edge"], lw=1.1))
            lx += 2.5

        op_badge_str = f"x |-> {a}x + {b_norm}" if b_norm != 0 else f"a = {a}"
        if is_singular:
            mode_badge = f"{mode.capitalize()} Mode | Singular gcd({a},{n})={orbit_meta.get('gcd', 0)} | tau={tau}, c={c_attr} | {op_badge_str}"
        else:
            mode_badge = f"{mode.capitalize()} Mode | Cycle c = {c} | {op_badge_str}"
        ax.text(14.5, 0.40, mode_badge, ha="right", va="center",
                fontsize=9.0, color="#64748B",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#111827", edgecolor="#374151", lw=1.0))

        fig.savefig(frame_fmt % f_idx, dpi=100)

    plt.close(fig)

    mp4_path = f"{output_path}.mp4"
    cmd = [
        "ffmpeg", "-y", "-framerate", str(fps), "-i", frame_fmt, "-i", wav_path,
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", mp4_path
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
    except subprocess.CalledProcessError as e:
        if e.stderr:
            print(f"FFMPEG ERROR: {e.stderr.decode('utf-8', errors='replace')}")
        raise
    shutil.rmtree(temp_dir, ignore_errors=True)
    return mp4_path

# =========================================================================
#  VIDEO k+2: SEQUENTIAL CLOCKWORK INSPECTION RENDERER
# =========================================================================

def compute_clock_layout(num_clocks):
    """Computes (xc, yc, R) layout for num_clocks on a 16:9 canvas."""
    if num_clocks == 1:
        return [(8.0, 4.35, 3.1)]
    elif num_clocks == 2:
        return [(4.3, 4.35, 2.65), (11.7, 4.35, 2.65)]
    elif num_clocks == 3:
        return [(2.9, 4.35, 2.05), (8.0, 4.35, 2.05), (13.1, 4.35, 2.05)]
    elif num_clocks == 4:
        return [(4.4, 6.15, 1.80), (11.6, 6.15, 1.80), (4.4, 2.55, 1.80), (11.6, 2.55, 1.80)]
    elif num_clocks <= 6:
        xs = [3.0, 8.0, 13.0]
        ys = [6.15, 2.55]
        layout = []
        for i in range(num_clocks):
            row = i // 3
            col = i % 3
            layout.append((xs[col], ys[row], 1.65))
        return layout
    else:
        n_cols = math.ceil(math.sqrt(num_clocks * (16 / 9)))
        n_rows = math.ceil(num_clocks / n_cols)
        xs = np.linspace(2.5, 13.5, n_cols)
        ys = np.linspace(6.3, 2.2, n_rows)
        r = min(11.0 / (2 * n_cols), 4.1 / (2 * n_rows)) * 0.85
        layout = []
        for i in range(num_clocks):
            row = i // n_cols
            col = i % n_cols
            layout.append((xs[col], ys[row], r))
        return layout

def render_sober_clockwork_video(phases, n, a, c, output_path, b=0, fps=30,
                                 tps=1.0, pause_dur=2.0, mode="clock",
                                 color_mode="auto", achiral_color=None,
                                 chiral_color=None, custom_colors=None,
                                 title_template=None, orbit_meta=None):
    """
    Renders Video k+2:
    Shows all k partitions in their ambient n-gon for each of the c dilation phases.
    A red second-hand ticks at tps (ticks per second) through one complete
    n-cycle (0 .. n-1 -> extra return to 0), with pause_dur pauses between each circuit.
    Each clock in sequence performs its circuit.
    Supports singular operators with zero-divisor voids and block collisions.
    """
    k_blocks = len(phases[0])
    cycle_phases = phases[:c]
    b_norm = b % n

    orbit_meta = orbit_meta or {"is_singular": False, "tau": 0, "c_attr": c, "gcd": 1}
    is_singular = orbit_meta.get("is_singular", False)
    tau = orbit_meta.get("tau", 0)
    c_attr = orbit_meta.get("c_attr", c)

    # Color configurations
    achiral_meta = {"fill": achiral_color or DEFAULT_ACHIRAL_PALETTE["fill"],
                    "edge": achiral_color or DEFAULT_ACHIRAL_PALETTE["edge"],
                    "name": "Achiral"}
    chiral_meta  = {"fill": chiral_color or DEFAULT_CHIRAL_PALETTE["fill"],
                    "edge": chiral_color or DEFAULT_CHIRAL_PALETTE["edge"],
                    "name": "Chiral"}

    palette = list(DEFAULT_DISTINCT_PALETTE)
    if custom_colors:
        palette = [{"fill": col, "edge": col, "name": f"Color {i+1}"} for i, col in enumerate(custom_colors)]

    circuit_ticks_count = n + 1
    circuit_ticks_dur = circuit_ticks_count / float(tps)
    phase_total_dur = circuit_ticks_dur + pause_dur
    total_duration = c * phase_total_dur
    total_frames = int(total_duration * fps)

    sample_rate = 44100
    n_samples = int(total_duration * sample_rate)
    audio = np.zeros(n_samples, dtype=np.float32)

    click_snd = synthesize_click(dur=0.035, f_click=2200)

    def add_sound(sec, snd):
        i0 = int(sec * sample_rate)
        i1 = min(i0 + len(snd), len(audio))
        if i0 < len(audio):
            audio[i0:i1] += snd[:i1 - i0]

    for p_idx in range(c):
        p_offset = p_idx * phase_total_dur
        for tick_idx in range(circuit_ticks_count):
            t_click = p_offset + (tick_idx / float(tps))
            add_sound(t_click, click_snd)

    temp_dir = tempfile.mkdtemp(prefix="affimos_clock_")
    wav_path = os.path.join(temp_dir, "clock_audio.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        int16_snd = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
        wf.writeframes(int16_snd.tobytes())

    clock_layouts = compute_clock_layout(c)
    clock_coords = []
    for p in range(c):
        xc, yc, R = clock_layouts[p]
        coords = [get_vertex_coords(i, n, xc, yc, R, mode=mode) for i in range(n)]
        clock_coords.append(coords)

    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    frame_fmt = os.path.join(temp_dir, "frame_%05d.png")

    for f_idx in range(total_frames):
        t_sec = f_idx / fps
        ax.clear()
        ax.set_xlim(0, 16)
        ax.set_ylim(0, 9)
        ax.axis("off")

        ax.fill_between([0, 16], 0, 9, color="#0B0F19")

        phase_idx = int(t_sec // phase_total_dur)
        if phase_idx >= c:
            phase_idx = c - 1
            rel_t = phase_total_dur
        else:
            rel_t = t_sec - phase_idx * phase_total_dur

        current_mosaic = cycle_phases[phase_idx]

        is_ticking = (rel_t < circuit_ticks_dur)
        if is_ticking:
            tick_step = int(rel_t * float(tps))
            active_vertex = tick_step % n
        else:
            tick_step = n
            active_vertex = 0

        matching_blocks = [b_idx for b_idx, blk in enumerate(current_mosaic) if active_vertex in blk]

        tmpl = title_template if title_template else DEFAULT_TITLE_CLOCK
        title_text = format_title_template(tmpl, n=n, a=a, k=k_blocks, c=c, b=b_norm, mode=mode)
        ax.text(8.0, 8.58, title_text, ha="center", va="center",
                fontsize=14.0, fontweight="bold", color="#F8FAFC")

        if is_ticking:
            v_lbl = format_vertex_label(active_vertex)
            if len(matching_blocks) == 0:
                sub = f"Phase {phase_idx + 1}/{c} Circuit: Tick {tick_step}/{n} -> Vertex {v_lbl} [Zero-Divisor Void / Exterior to Image]"
            elif len(matching_blocks) == 1:
                sub = f"Phase {phase_idx + 1}/{c} Circuit: Tick {tick_step}/{n} -> Vertex {v_lbl} (Block P{matching_blocks[0] + 1})"
            else:
                blk_names = ", ".join(f"P{b + 1}" for b in matching_blocks)
                sub = f"Phase {phase_idx + 1}/{c} Circuit: Tick {tick_step}/{n} -> Vertex {v_lbl} [COLLISION: {blk_names}]"
        else:
            sub = f"Phase {phase_idx + 1}/{c} Complete -> [{pause_dur:g}-Second Respiration Pause]"
        ax.text(8.0, 8.20, sub, ha="center", va="center", fontsize=11.0, color="#94A3B8")

        for p in range(c):
            xc, yc, R = clock_layouts[p]
            coords = clock_coords[p]
            phase_mosaic = cycle_phases[p]
            is_this_clock_active = (p == phase_idx)
            scale = R / 2.65

            if is_this_clock_active and is_ticking:
                card = FancyBboxPatch((xc - R - 0.45 * scale, yc - R - 0.95 * scale),
                                      2 * (R + 0.45 * scale), 2 * R + 1.85 * scale,
                                      boxstyle="round,pad=0.2", facecolor="#111827",
                                      edgecolor="#0284C7", lw=1.5, alpha=0.45, zorder=0)
                ax.add_patch(card)
            else:
                card = FancyBboxPatch((xc - R - 0.45 * scale, yc - R - 0.95 * scale),
                                      2 * (R + 0.45 * scale), 2 * R + 1.85 * scale,
                                      boxstyle="round,pad=0.2", facecolor="#0E131F",
                                      edgecolor="#1E293B", lw=1.0, alpha=0.35, zorder=0)
                ax.add_patch(card)

            ax.add_patch(Circle((xc, yc), R, fill=False, edgecolor="#1E293B", lw=1.2, zorder=1))
            wire_edge = "#475569" if is_this_clock_active else "#283445"
            wire = Polygon(coords, fill=False, edgecolor=wire_edge, lw=1.4 * scale, ls="--", zorder=2)
            ax.add_patch(wire)

            for i, (vx, vy) in enumerate(coords):
                is_origin = (i == 0)
                dot_col = "#EF4444" if is_origin else ("#94A3B8" if is_this_clock_active else "#475569")
                dot_sz = max(2.5, (4.5 if is_origin else 3.5) * scale)
                ax.plot(vx, vy, "o", color=dot_col, ms=dot_sz, zorder=3)

                ang_deg = get_vertex_angle_deg(i, n, mode=mode)
                ang_rad = math.radians(ang_deg)
                tx = xc + (R + 0.35 * scale) * math.cos(ang_rad)
                ty = yc + (R + 0.35 * scale) * math.sin(ang_rad)
                lbl_weight = "bold" if is_origin else "normal"
                lbl_col = "#EF4444" if is_origin else ("#E2E8F0" if is_this_clock_active else "#64748B")
                ax.text(tx, ty, format_vertex_label(i), ha="center", va="center",
                        fontsize=max(6.5, 9.0 * scale), fontweight=lbl_weight, color=lbl_col, zorder=3)

            for b_idx, blk in enumerate(phase_mosaic):
                achiral = is_block_achiral(cycle_phases[0][b_idx], n)
                if color_mode == "chirality":
                    color_meta = achiral_meta if achiral else chiral_meta
                else:
                    color_meta = palette[b_idx % len(palette)]

                unique_v = sorted(list(set(blk)))
                is_active_block = (is_this_clock_active and is_ticking and (b_idx in matching_blocks))
                fill_alpha = 0.52 if is_active_block else (0.32 if is_this_clock_active else 0.16)
                edge_lw = max(1.2, (2.6 if is_active_block else 1.8) * scale)
                edge_col = color_meta["edge"] if is_this_clock_active else color_meta["fill"]

                if len(unique_v) >= 3:
                    poly_pts = [coords[v] for v in unique_v]
                    poly = Polygon(poly_pts, closed=True, facecolor=color_meta["fill"], alpha=fill_alpha,
                                   edgecolor=edge_col, lw=edge_lw, zorder=4)
                    ax.add_patch(poly)
                elif len(unique_v) == 2:
                    p0 = coords[unique_v[0]]
                    p1 = coords[unique_v[1]]
                    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=edge_col, lw=max(1.8, 3.2 * scale), zorder=4)
                elif len(unique_v) == 1:
                    p0 = coords[unique_v[0]]
                    ax.add_patch(Circle(p0, 0.28 * scale, fill=True, facecolor=color_meta["fill"],
                                        alpha=fill_alpha, edgecolor=edge_col, lw=1.8 * scale, zorder=4))

                for v in unique_v:
                    px, py = coords[v]
                    is_curr_v = (is_this_clock_active and is_ticking and v == active_vertex)
                    disk_sz = max(6.5, (13.5 if is_curr_v else 9.5) * scale)
                    ring_col = "#F8FAFC" if is_curr_v else (color_meta["edge"] if is_this_clock_active else "#64748B")
                    disk_mfc = "#FFFFFF" if is_this_clock_active else "#94A3B8"
                    ax.plot(px, py, "o", mfc=disk_mfc, mec=ring_col, ms=disk_sz, mew=2.0 * scale, zorder=5)

                    if is_curr_v:
                        ax.add_patch(Circle((px, py), 0.25 * scale, fill=False, edgecolor=color_meta["edge"],
                                            lw=2.2, alpha=0.9, zorder=6))

            if is_this_clock_active:
                needle_deg = get_vertex_angle_deg(active_vertex, n, mode=mode)
                hand_col = "#EF4444"
                hub_edge = "#7F1D1D"
            else:
                needle_deg = get_vertex_angle_deg(0, n, mode=mode)
                hand_col = "#7F1D1D"
                hub_edge = "#450A0A"

            needle_rad = math.radians(needle_deg)
            nx = xc + (R + 0.14 * scale) * math.cos(needle_rad)
            ny = yc + (R + 0.14 * scale) * math.sin(needle_rad)
            tail_x = xc - 0.42 * scale * math.cos(needle_rad)
            tail_y = yc - 0.42 * scale * math.sin(needle_rad)

            ax.plot([tail_x, nx], [tail_y, ny], color=hand_col, lw=max(1.5, 2.2 * scale), solid_capstyle="round", zorder=7)
            ax.add_patch(Circle((xc, yc), 0.12 * scale, facecolor=hand_col, edgecolor=hub_edge, lw=1.0, zorder=8))
            ax.add_patch(Circle((tail_x, tail_y), 0.07 * scale, facecolor=hand_col, edgecolor=hub_edge, lw=0.8, zorder=8))

            top_y = yc + R + 0.65 * scale
            bot_y = yc - R - 0.72 * scale

            if is_singular:
                if p == 0:
                    stage_name = "Phase 1 [Initial]"
                elif p <= tau:
                    stage_name = f"Phase {p+1} [Transient \\tau_{p}]"
                else:
                    stage_name = f"Phase {p+1} [Attractor {p - tau}]"
            else:
                stage_name = f"Phase {p+1}"

            if is_this_clock_active and is_ticking:
                tag_str = f"▶ {stage_name} Active"
                tag_col = "#38BDF8"
            elif is_this_clock_active:
                tag_str = f"{stage_name} [Pause]"
                tag_col = "#F59E0B"
            elif p < phase_idx:
                tag_str = f"{stage_name} [Complete]"
                tag_col = "#10B981"
            else:
                tag_str = f"{stage_name} [Standby]"
                tag_col = "#64748B"

            ax.text(xc, top_y, tag_str, ha="center", va="center",
                    fontsize=max(7.5, 10.0 * scale), fontweight="bold", color=tag_col, zorder=9)

            slash_str = format_mosaic_slash(phase_mosaic, n)
            ax.text(xc, bot_y, slash_str, ha="center", va="center",
                    fontsize=max(7.5, 9.5 * scale), fontweight="bold", color="#CBD5E1", zorder=9)

        lx = 1.5
        for b_idx in range(k_blocks):
            achiral = is_block_achiral(cycle_phases[0][b_idx], n)
            if color_mode == "chirality":
                color_meta = achiral_meta if achiral else chiral_meta
            else:
                color_meta = palette[b_idx % len(palette)]

            orig_len = len(cycle_phases[0][b_idx])
            curr_len = len(set(cycle_phases[phase_idx][b_idx]))
            chirality_tag = "Achiral" if achiral else "Chiral"
            if curr_len < orig_len:
                badge_text = f"P{b_idx+1}: {curr_len}v [COLLAPSED from {orig_len}v]"
            else:
                badge_text = f"P{b_idx+1}: {curr_len}v [{chirality_tag}]"

            ax.text(lx, 0.40, badge_text, ha="left", va="center",
                    fontsize=9.0, fontweight="bold", color=color_meta["edge"],
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="#1E293B", edgecolor=color_meta["edge"], lw=1.1))
            lx += 2.5

        op_badge_str = f"x |-> {a}x + {b_norm}" if b_norm != 0 else f"a = {a}"
        if is_singular:
            mode_badge = f"{mode.capitalize()} Mode | Singular gcd({a},{n})={orbit_meta.get('gcd', 0)} | {c} Clocks | {op_badge_str}"
        else:
            mode_badge = f"{mode.capitalize()} Mode | {c} Clocks | {tps:g} tps | {op_badge_str}"
        ax.text(14.5, 0.40, mode_badge, ha="right", va="center",
                fontsize=9.0, color="#64748B",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#111827", edgecolor="#374151", lw=1.0))

        fig.savefig(frame_fmt % f_idx, dpi=100)

    plt.close(fig)

    mp4_path = f"{output_path}.mp4"
    cmd = [
        "ffmpeg", "-y", "-framerate", str(fps), "-i", frame_fmt, "-i", wav_path,
        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", mp4_path
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True)
    except subprocess.CalledProcessError as e:
        if e.stderr:
            print(f"FFMPEG ERROR: {e.stderr.decode('utf-8', errors='replace')}")
        raise
    shutil.rmtree(temp_dir, ignore_errors=True)
    return mp4_path

# =========================================================================
#  STUDIO ORCHESTRATION PIPELINE
# =========================================================================

def run_affimosagen_studio(mosaic_input, multiplier=None, shift=0, output_target=None,
                           explicit_n=None, fps=30, mode="clock",
                           tps=1.0, pause_dur=2.0, color_mode="auto",
                           achiral_color=None, chiral_color=None, custom_colors=None,
                           title_block=None, title_mosaic=None, title_clock=None,
                           morph_dur=2.4, sort_dur=0.8, hold_dur=1.2,
                           intro_dur=1.0, outro_dur=1.5,
                           ignore_warnings=False, steps=None):
    """Executes the full affimosagen studio pipeline, generating all k+2 videos."""
    print("=================================================================")
    print(" Affimosagen: Affine Mosaic Generator Studio")
    print("=================================================================")

    # Parse input from file or string
    if os.path.isfile(mosaic_input):
        manifest = parse_mosaic_file(mosaic_input)
        mosaic_blocks = parse_mosaic_input(manifest["mosaic_raw"])
        mult = multiplier if multiplier is not None else manifest["multiplier"]
        shft = shift if shift != 0 else manifest.get("shift", 0)
        target = manifest["output"] if not output_target else output_target
        explicit_n = manifest.get("explicit_n", explicit_n) if explicit_n is None else explicit_n
        fps = manifest.get("fps", fps)
        mode = manifest.get("mode", mode) if mode == "clock" else mode
        tps = manifest.get("tick_rate", tps) if tps == 1.0 else tps
        pause_dur = manifest.get("inter_clock_pause", pause_dur) if pause_dur == 2.0 else pause_dur
        color_mode = manifest.get("color_mode", color_mode) if color_mode == "auto" else color_mode
        achiral_color = manifest.get("achiral_color", achiral_color) if not achiral_color else achiral_color
        chiral_color = manifest.get("chiral_color", chiral_color) if not chiral_color else chiral_color
        custom_colors = manifest.get("colors", custom_colors) if not custom_colors else custom_colors
        title_block = manifest.get("title_block", title_block) if not title_block else title_block
        title_mosaic = manifest.get("title_mosaic", title_mosaic) if not title_mosaic else title_mosaic
        title_clock = manifest.get("title_clock", title_clock) if not title_clock else title_clock
        morph_dur = manifest.get("morph_dur", morph_dur) if morph_dur == 2.4 else morph_dur
        sort_dur = manifest.get("sort_dur", sort_dur) if sort_dur == 0.8 else sort_dur
        hold_dur = manifest.get("hold_dur", hold_dur) if hold_dur == 1.2 else hold_dur
        intro_dur = manifest.get("intro_dur", intro_dur) if intro_dur == 1.0 else intro_dur
        outro_dur = manifest.get("outro_dur", outro_dur) if outro_dur == 1.5 else outro_dur
        ignore_warnings = ignore_warnings or manifest.get("ignore_warnings", False)
        steps = steps if steps is not None else manifest.get("steps", None)
    else:
        mosaic_blocks = parse_mosaic_input(mosaic_input)
        mult = multiplier
        shft = shift
        target = output_target if output_target else "media/sober_mosaic"

    k = len(mosaic_blocks)
    print(f"Input Mosaic:        {k} parts / blocks")
    for idx, b in enumerate(mosaic_blocks):
        print(f"  Block P_{idx+1}: cardinality {len(b)} -> {b}")

    # Validate and resolve
    n, legit_mults, c, phases, orbit_meta = validate_and_resolve(
        mosaic_blocks, mult, shift=shft, explicit_n=explicit_n,
        ignore_warnings=ignore_warnings, explicit_steps=steps
    )
    shft_norm = shft % n

    print(f"\nAmbient Geometry:    Regular {n}-gon (Z_{n})")
    print(f"Affine Multipliers:  Legitimate units in (Z_{n})*: {legit_mults}")
    if orbit_meta["is_singular"]:
        print(f"Affine Operator:     x |-> {mult}x + {shft_norm} (mod {n}) [SINGULAR: gcd({mult}, {n}) = {orbit_meta['gcd']} != 1]")
        print(f"Kernel ker(\\mu_a):   {orbit_meta['kernel']} (size {len(orbit_meta['kernel'])})")
        print(f"Image Subspace:      Im(f) = {orbit_meta['image']} (size {len(orbit_meta['image'])})")
        print(f"Orbit Trajectory:    Transient tau = {orbit_meta['tau']}, Attractor c_attr = {orbit_meta['c_attr']} (Total c = {c} stages)")
    else:
        print(f"Affine Operator:     x |-> {mult}x + {shft_norm} (mod {n}) [gcd({mult}, {n}) == 1]")
        print(f"Affine-Mosaic Cycle: c = {c} phases")
    for p_idx in range(len(phases)):
        tag = ""
        if p_idx == 0:
            tag = " [Initial Canonical Mosaic]"
        elif orbit_meta["is_singular"] and p_idx == orbit_meta["tau"]:
            tag = f" [Attractor Entry (Phase {p_idx})]"
        print(f"  Phase {p_idx}: {phases[p_idx]}{tag}")

    print(f"\nPresentation Mode:   {mode.upper()} ({'0-top-clockwise' if mode == 'clock' else '0-right-anticlockwise'})")
    print(f"Color Configuration: mode='{color_mode}' (achiral={achiral_color or DEFAULT_ACHIRAL_PALETTE['fill']}, chiral={chiral_color or DEFAULT_CHIRAL_PALETTE['fill']})")
    print(f"Clockwork Timing:    {tps} tps ({1.0/tps:.2f}s per tick), {pause_dur}s pause between circuits")
    print(f"Animation Timing:    morph={morph_dur}s, untangle={sort_dur}s, settled={hold_dur}s")

    # Audit chirality of input blocks
    print("\nBlock Chirality Inventory (D_n reflectional symmetry):")
    for idx, b in enumerate(mosaic_blocks):
        ach = is_block_achiral(b, n)
        print(f"  Block P_{idx+1}: {'ACHIRAL (dihedrally symmetric)' if ach else 'CHIRAL (enantiomorphic)'}")

    if not os.path.isabs(target):
        target = os.path.abspath(target)
    os.makedirs(os.path.dirname(target), exist_ok=True)

    print(f"\nTarget Basename:     {target}")
    print(f"Total Videos:        k + 2 = {k} + 2 = {k + 2} videos\n")

    deliverables = []

    # Videos 1..k: Individual partition dilations
    for b_idx in range(k):
        vid_num = b_idx + 1
        out_name = f"{target}_p{vid_num}_dilation"
        print(f">>> [Video {vid_num}/{k+2}] Generating Block P_{vid_num} Dilation (c={c} stages)...")
        mp4 = render_sober_dilation_video(
            phases, [b_idx], n, mult, c, out_name, b=shft_norm, fps=fps, mode=mode,
            color_mode=color_mode, achiral_color=achiral_color, chiral_color=chiral_color,
            custom_colors=custom_colors, title_template=title_block,
            morph_dur=morph_dur, sort_dur=sort_dur, hold_dur=hold_dur,
            intro_dur=intro_dur, outro_dur=outro_dur, orbit_meta=orbit_meta
        )
        deliverables.append((f"Video {vid_num}: Block P_{vid_num} Dilation", mp4))

    # Video k+1: Mosaic dilation (all k blocks together)
    vid_num = k + 1
    out_name = f"{target}_mosaic_dilation"
    print(f"\n>>> [Video {vid_num}/{k+2}] Generating Combined Mosaic Dilation (All {k} blocks together)...")
    mp4 = render_sober_dilation_video(
        phases, list(range(k)), n, mult, c, out_name, b=shft_norm, fps=fps, mode=mode,
        color_mode=color_mode, achiral_color=achiral_color, chiral_color=chiral_color,
        custom_colors=custom_colors, title_template=title_mosaic,
        morph_dur=morph_dur, sort_dur=sort_dur, hold_dur=hold_dur,
        intro_dur=intro_dur, outro_dur=outro_dur, orbit_meta=orbit_meta
    )
    deliverables.append((f"Video {vid_num}: Mosaic Dilation (All Blocks)", mp4))

    # Video k+2: Clockwork inspection
    vid_num = k + 2
    out_name = f"{target}_clockwork_inspection"
    print(f"\n>>> [Video {vid_num}/{k+2}] Generating Clockwork Inspection ({tps} tps, {c} circuits, {pause_dur}s pause)...")
    mp4 = render_sober_clockwork_video(
        phases, n, mult, c, out_name, b=shft_norm, fps=fps, tps=tps, pause_dur=pause_dur,
        mode=mode, color_mode=color_mode, achiral_color=achiral_color,
        chiral_color=chiral_color, custom_colors=custom_colors, title_template=title_clock,
        orbit_meta=orbit_meta
    )
    deliverables.append((f"Video {vid_num}: Clockwork Inspection ({c} circuits)", mp4))

    print("\n=================================================================")
    print(" AFFIMOSAGEN EXECUTION COMPLETE!")
    print(" Deliverables Generated:")
    for label, path in deliverables:
        sz = os.path.getsize(path) / 1024.0
        print(f"  • {label:<38s}: {path} ({sz:.1f} KB)")
    print("=================================================================")
    return deliverables

def main():
    parser = argparse.ArgumentParser(
        description="Affimosagen: Affine Mosaic Generator Studio for Polyhedral & Clockwork Dilations.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  affimosagen bebop_tetramer.mos
  affimosagen --mosaic "/014579AB/2368/" -a 5 -b 0 -o media/bebop_dimer
  affimosagen --mosaic "/014579AB/2368/" -a 5 -b 1 -o media/bebop_tetramer
  affimosagen --mosaic "/014579AB/2368/" -a 6 -b 0 -o media/bebop_singular_a6 -f
  affimosagen --mosaic "/014579AB/2368/" -a 4 -b 1 -o media/bebop_singular_a4 -f
  affimosagen --mosaic "/014/268/357/" -a 2 -o media/z9_affine --color-mode chirality
        """
    )
    parser.add_argument("script", nargs="?", help="Path to .mos script manifest")
    parser.add_argument("-c", "--config", dest="config_file", help="Path to .mos / .conf script manifest")
    parser.add_argument("-m", "--mosaic", help="Mosaic string (Base-36 slash notation or {{0,1},...})")
    parser.add_argument("-a", "--multiplier", type=int, help="Affine multiplier a in x |-> ax + b")
    parser.add_argument("-b", "--shift", "--offset", type=int, default=0, help="Affine translation/shift b in x |-> ax + b (default: 0)")
    parser.add_argument("-n", "--ambient-n", type=int, help="Explicit ambient regular n-gon ring (default: deduced)")
    parser.add_argument("-o", "--output", help="Output basename path (e.g. media/bebop_sober)")
    parser.add_argument("-f", "--force", "--ignore-warnings", dest="ignore_warnings", action="store_true",
                        help="Ignore singular/zero-divisor warnings and proceed with non-invertible affine exploration")
    parser.add_argument("--steps", "--stages", type=int, default=None,
                        help="Explicit number of dilation steps / stages to render (default: auto-detected cycle or transient+attractor)")
    parser.add_argument("--fps", type=int, default=30, help="Frames per second (default: 30)")
    parser.add_argument("--mode", "--orientation", choices=["clock", "maths"], default="clock",
                        help="Geometry coordinate presentation mode: 'clock' (0-top-clockwise) or 'maths' (0-right-anticlockwise)")
    parser.add_argument("--tps", "--tick-rate", type=float, default=1.0,
                        help="Final clock inspection tick rate in ticks per second (default: 1.0 tps)")
    parser.add_argument("--pause", "--inter-clock-pause", type=float, default=2.0,
                        help="Inter-circuit pause duration in seconds (default: 2.0 s)")
    parser.add_argument("--color-mode", choices=["auto", "chirality", "distinct"], default="auto",
                        help="Color strategy: 'auto' (chirality for 1..k, distinct for k+1..k+2), 'chirality', or 'distinct'")
    parser.add_argument("--achiral-color", help="Hex color for achiral blocks (default: #2563EB)")
    parser.add_argument("--chiral-color", help="Hex color for chiral blocks (default: #E11D48)")
    parser.add_argument("--colors", help="Comma-separated custom palette of hex colors")
    parser.add_argument("--morph-dur", type=float, default=2.4, help="Duration of dilation morph in seconds (default: 2.4s)")
    parser.add_argument("--sort-dur", type=float, default=0.8, help="Duration of chord untangling in seconds (default: 0.8s)")
    parser.add_argument("--hold-dur", type=float, default=1.2, help="Duration of settled observation rest in seconds (default: 1.2s)")
    parser.add_argument("--intro-dur", type=float, default=1.0, help="Intro pause duration in seconds (default: 1.0s)")
    parser.add_argument("--outro-dur", type=float, default=1.5, help="Outro pause duration in seconds (default: 1.5s)")
    parser.add_argument("--title-block", help="Custom title template for Videos 1..k ({n}, {a}, {b}, {k}, {c}, {op}, {p}, {pv}, etc.)")
    parser.add_argument("--title-mosaic", help="Custom title template for Video k+1")
    parser.add_argument("--title-clock", help="Custom title template for Video k+2")

    args = parser.parse_args()

    # Verify that ffmpeg is available on PATH for MP4 compilation
    if not shutil.which("ffmpeg"):
        sys.stderr.write(
            "\nError: 'ffmpeg' binary not found on PATH.\n"
            "affimosagen requires FFmpeg to encode MP4 video animations.\n"
            "Please install FFmpeg:\n"
            "  • Ubuntu/Debian/WSL: sudo apt update && sudo apt install ffmpeg\n"
            "  • macOS (Homebrew):  brew install ffmpeg\n"
            "  • Fedora:            sudo dnf install ffmpeg\n"
            "  • Arch Linux:        sudo pacman -S ffmpeg\n\n"
        )
        sys.exit(1)

    script_path = args.config_file if args.config_file else args.script
    custom_colors = [c.strip() for c in args.colors.split(",")] if args.colors else None

    if script_path:
        run_affimosagen_studio(
            script_path, multiplier=args.multiplier, shift=args.shift, output_target=args.output,
            explicit_n=args.ambient_n, fps=args.fps, mode=args.mode, tps=args.tps,
            pause_dur=args.pause, color_mode=args.color_mode, achiral_color=args.achiral_color,
            chiral_color=args.chiral_color, custom_colors=custom_colors, title_block=args.title_block,
            title_mosaic=args.title_mosaic, title_clock=args.title_clock,
            morph_dur=args.morph_dur, sort_dur=args.sort_dur, hold_dur=args.hold_dur,
            intro_dur=args.intro_dur, outro_dur=args.outro_dur,
            ignore_warnings=args.ignore_warnings, steps=args.steps
        )
    elif args.mosaic and args.multiplier is not None:
        run_affimosagen_studio(
            args.mosaic, multiplier=args.multiplier, shift=args.shift, output_target=args.output,
            explicit_n=args.ambient_n, fps=args.fps, mode=args.mode, tps=args.tps,
            pause_dur=args.pause, color_mode=args.color_mode, achiral_color=args.achiral_color,
            chiral_color=args.chiral_color, custom_colors=custom_colors, title_block=args.title_block,
            title_mosaic=args.title_mosaic, title_clock=args.title_clock,
            morph_dur=args.morph_dur, sort_dur=args.sort_dur, hold_dur=args.hold_dur,
            intro_dur=args.intro_dur, outro_dur=args.outro_dur,
            ignore_warnings=args.ignore_warnings, steps=args.steps
        )
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
