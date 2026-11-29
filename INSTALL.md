# Installing and Setting Up `affimosagen`

`affimosagen` requires **Python 3.9+** and the **FFmpeg** multimedia encoder.

---

## 1. Prerequisites

### System Binaries (FFmpeg & Python)

* **Ubuntu / Debian / WSL2**:
  ```bash
  sudo apt update
  sudo apt install -y python3 python3-pip python3-venv ffmpeg
  ```
* **macOS (Homebrew)**:
  ```bash
  brew install python ffmpeg
  ```
* **Fedora / RHEL**:
  ```bash
  sudo dnf install -y python3 python3-pip ffmpeg
  ```
* **Arch Linux**:
  ```bash
  sudo pacman -S python python-pip ffmpeg
  ```

### Python Libraries
Install the core scientific visualization dependencies:
```bash
pip install -r requirements.txt
```
or directly:
```bash
pip install numpy matplotlib
```

---

## 2. Global Command Installation

To make `affimosagen` available system-wide on your `$PATH`:

```bash
# Assuming ~/bin or ~/.local/bin or ~/gemai/bin is on your $PATH:
ln -sf /home/paul/gemai/affimosagen/affimosagen.py ~/gemai/bin/affimosagen
chmod +x /home/paul/gemai/affimosagen/affimosagen.py
```

Verify your installation:
```bash
affimosagen --help
```

---

## 3. Quick Verification Test

Render a quick test suite (the $\mathbb{Z}_{12}$ pure multiplier dimer for the Bebop mosaic):
```bash
affimosagen --mosaic "/014579AB/2368/" -a 5 -o media/test_dimer --fps 15
```

This compiles 4 videos in `media/`:
1. `media/test_dimer_p1_dilation.mp4`: Block $P_1$ morph & untangling.
2. `media/test_dimer_p2_dilation.mp4`: Block $P_2$ morph & untangling.
3. `media/test_dimer_mosaic_dilation.mp4`: Combined mosaic dilation.
4. `media/test_dimer_clockwork_inspection.mp4`: Side-by-side clockwork inspection.
