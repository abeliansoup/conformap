# Conformal Mapper

**WARNING: This is a purely vibe-coded repo. It is subsloptimal. I make no guarantees about anything; use at your own peril. The standard caveats apply. If symptoms persist, etc.**

## What

Applies conformal (angle-preserving) mappings to images, creating a new image with those transformations applied, and (optinally) an animation of the process. (Also, technically the last two transformations are not actually conformal, but they're here now so).

<br>
<img src="assets/transformation.gif" width="500" alt="Example transformation animation"> <br>

## Available Mappings

Starting with this input image <br>

<img src="assets/input.jpeg" width="300" alt="Example transformation animation"> <br>
a sampling of transformations goes as:

| Mapping | Description | `-s 0.5` | `-s 1.5` | `-s 2.5` |
| ------ | ----------- | --- | --- | --- |
| `mobius` | Mobius transform | ![`mobius_05.png`](assets/mobius_05.png) | ![`mobius_15.png`](assets/mobius_15.png) | ![`mobius_25.png`](assets/mobius_25.png) |
| `spiral` | Logarithmic spiral | ![`spiral_05.png`](assets/spiral_05.png) | ![`spiral_15.png`](assets/spiral_15.png) | ![`spiral_25.png`](assets/spiral_25.png) |
| `joukowski` | Joukowski airfoil transform | ![`joukowski_05.png`](assets/joukowski_05.png) | ![`joukowski_15.png`](assets/joukowski_15.png) | ![`joukowski_25.png`](assets/joukowski_25.png) |
| `exp` | Complex exponential | ![`exp_05.png`](assets/exp_05.png) | ![`exp_15.png`](assets/exp_15.png) | ![`exp_25.png`](assets/exp_25.png) |
| `log` | Complex logarithm | ![`log_05.png`](assets/log_05.png) | ![`log_15.png`](assets/log_15.png) | ![`log_25.png`](assets/log_25.png) |
| `power` | Power mapping (z^n) | ![`power_05.png`](assets/power_05.png) | ![`power_15.png`](assets/power_15.png) | ![`power_25.png`](assets/power_25.png) |
| `sin` | Complex sine | ![`sin_05.png`](assets/sin_05.png) | ![`sin_15.png`](assets/sin_15.png) | ![`sin_25.png`](assets/sin_25.png) |
| `inversion` | Circle inversion (1/z) | ![`inversion_05.png`](assets/inversion_05.png) | ![`inversion_15.png`](assets/inversion_15.png) | ![`inversion_25.png`](assets/inversion_25.png) |
| `swirl` | Swirl distortion | ![`swirl_05.png`](assets/swirl_05.png) | ![`swirl_15.png`](assets/swirl_15.png) | ![`swirl_25.png`](assets/swirl_25.png) |
| `droste` | Droste effect (recursive zoom) | ![`droste_05.png`](assets/droste_05.png) | ![`droste_15.png`](assets/droste_15.png) | ![`droste_25.png`](assets/droste_25.png) |

## Installation

### Using uv (recommended)

```bash
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

### Using pip

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

### Basic transformation

```bash
python conformal_map.py input.jpg -o output.png -m mobius
```

### List available mappings

```bash
python conformal_map.py --list
```

### Create animated GIF

```bash
python conformal_map.py input.jpg -g animation.gif -m swirl -n 60 --duration 30
```

### Create MP4 video

```bash
python conformal_map.py input.jpg --mp4 animation.mp4 -m droste -n 60
```

Note: MP4 output requires ffmpeg to be installed.

### Options

| Option | Description |
| ------ | ----------- |
| `-o, --output` | Output image path (default: output.png) |
| `-m, --mapping` | Conformal mapping to apply |
| `-s, --scale` | Scale factor for complex plane (default: 2.0) |
| `-g, --gif` | Output GIF path for animation |
| `--mp4` | Output MP4 path for animation |
| `-n, --frames` | Number of frames for animation (default: 30) |
| `--duration` | Duration per frame in ms (default: 50) |
| `-l, --list` | List available mappings |

## Running with uv (without installing)

```bash
uv run --with numpy --with pillow --with tqdm conformal_map.py input.jpg -m spiral -s 1.5
```
