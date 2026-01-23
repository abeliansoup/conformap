#!/usr/bin/env python3
import numpy as np
from PIL import Image
import argparse
from typing import Callable
import sys
from tqdm import tqdm
import subprocess
import tempfile
import os


def complex_to_pixel(z: np.ndarray, width: int, height: int, scale: float) -> tuple[np.ndarray, np.ndarray]:
    x = (z.real / scale + 1) * width / 2
    y = (z.imag / scale + 1) * height / 2
    return x, y


def pixel_to_complex(x: np.ndarray, y: np.ndarray, width: int, height: int, scale: float) -> np.ndarray:
    real = (2 * x / width - 1) * scale
    imag = (2 * y / height - 1) * scale
    return real + 1j * imag


def mobius(z: np.ndarray, a: complex = 0.5, b: complex = 0, c: complex = 0, d: complex = 1) -> np.ndarray:
    return (a * z + b) / (c * z + d + 1e-10)


def logarithmic_spiral(z: np.ndarray, k: float = 0.2) -> np.ndarray:
    r = np.abs(z) + 1e-10
    theta = np.angle(z)
    new_r = np.exp(k * theta)
    return new_r * np.exp(1j * np.log(r))


def joukowski(z: np.ndarray, c: float = 0.5) -> np.ndarray:
    return z + c**2 / (z + 1e-10)


def exp_map(z: np.ndarray, scale: float = 1.0) -> np.ndarray:
    return np.exp(z * scale)


def log_map(z: np.ndarray) -> np.ndarray:
    return np.log(z + 1e-10 + 1e-10j)


def power_map(z: np.ndarray, n: float = 2.0) -> np.ndarray:
    return z ** n


def sin_map(z: np.ndarray) -> np.ndarray:
    return np.sin(z)


def inversion(z: np.ndarray) -> np.ndarray:
    return 1 / (z + 1e-10)


def swirl(z: np.ndarray, strength: float = 2.0) -> np.ndarray:
    r = np.abs(z)
    theta = np.angle(z)
    return r * np.exp(1j * (theta + strength * r))


def droste(z: np.ndarray, r1: float = 0.3, r2: float = 1.0) -> np.ndarray:
    alpha = np.log(r2 / r1) / (2 * np.pi)
    f = z ** (1 / (1 + 1j * alpha))
    return f


MAPPINGS = {
    'mobius': lambda z: mobius(z, a=0.6+0.2j, b=0.1, c=0.2, d=1),
    'spiral': logarithmic_spiral,
    'joukowski': joukowski,
    'exp': exp_map,
    'log': log_map,
    'power': lambda z: power_map(z, 1.5),
    'sin': sin_map,
    'inversion': inversion,
    'swirl': swirl,
    'droste': droste,
}


def apply_conformal_map(
    image: np.ndarray,
    mapping: Callable[[np.ndarray], np.ndarray],
    output_scale: float = 2.0,
    inverse: bool = True,
    t: float = 1.0
) -> np.ndarray:
    height, width = image.shape[:2]
    out_height, out_width = height, width

    y_coords, x_coords = np.mgrid[0:out_height, 0:out_width]

    z = pixel_to_complex(x_coords, y_coords, out_width, out_height, output_scale)

    if inverse:
        try:
            w = mapping(z)
        except:
            w = z
    else:
        w = mapping(z)

    if t < 1.0:
        w = z + t * (w - z)

    src_x, src_y = complex_to_pixel(w, width, height, output_scale)

    src_x = np.clip(src_x, 0, width - 1).astype(np.float32)
    src_y = np.clip(src_y, 0, height - 1).astype(np.float32)

    x0 = np.floor(src_x).astype(int)
    y0 = np.floor(src_y).astype(int)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)

    dx = src_x - x0
    dy = src_y - y0

    if len(image.shape) == 3:
        dx = dx[:, :, np.newaxis]
        dy = dy[:, :, np.newaxis]

    result = (
        image[y0, x0] * (1 - dx) * (1 - dy) +
        image[y0, x1] * dx * (1 - dy) +
        image[y1, x0] * (1 - dx) * dy +
        image[y1, x1] * dx * dy
    )

    return result.astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description='Apply conformal mappings to images')
    parser.add_argument('input', help='Input image path')
    parser.add_argument('-o', '--output', default='output.png', help='Output image path')
    parser.add_argument('-m', '--mapping', default='mobius', choices=list(MAPPINGS.keys()),
                        help='Conformal mapping to apply')
    parser.add_argument('-s', '--scale', type=float, default=2.0,
                        help='Scale factor for complex plane mapping')
    parser.add_argument('--png-optimize', action='store_true',
                        help='When output is PNG, enable Pillow optimize=True')
    parser.add_argument('--png-compress-level', type=int, default=None,
                        help='When output is PNG, set compress_level (0-9). Higher = smaller/slower.')
    parser.add_argument('--png-quantize', type=int, default=0,
                        help='When output is PNG, quantize to N colors (e.g. 256) for much smaller files (lossy).')
    parser.add_argument('--png-no-dither', action='store_true',
                        help='When quantizing PNG, disable dithering.')
    parser.add_argument('-l', '--list', action='store_true', help='List available mappings')
    parser.add_argument('-g', '--gif', help='Output GIF path for animation')
    parser.add_argument('-n', '--frames', type=int, default=30, help='Number of frames for GIF animation')
    parser.add_argument('--duration', type=int, default=50, help='Duration per frame in milliseconds')
    parser.add_argument('--mp4', help='Output MP4 path for animation')

    args = parser.parse_args()

    if args.list:
        print("Available conformal mappings:")
        for name in MAPPINGS:
            print(f"  - {name}")
        return

    try:
        img = Image.open(args.input).convert('RGB')
    except Exception as e:
        print(f"Error loading image: {e}", file=sys.stderr)
        sys.exit(1)

    img_array = np.array(img)

    mapping = MAPPINGS[args.mapping]

    if args.gif or args.mp4:
        frames = []
        for i in tqdm(range(args.frames), desc="Generating frames"):
            t = i / (args.frames - 1)
            frame = apply_conformal_map(img_array, mapping, output_scale=args.scale, t=t)
            frames.append(Image.fromarray(frame))

        if args.gif:
            print("Saving GIF...")
            frames[0].save(
                args.gif,
                save_all=True,
                append_images=frames[1:],
                duration=args.duration,
                loop=0
            )
            print(f"Saved animation to {args.gif}")

        if args.mp4:
            fps = 1000 / args.duration
            with tempfile.TemporaryDirectory() as tmpdir:
                for i, frame in tqdm(enumerate(frames), total=len(frames), desc="Saving frames"):
                    frame.save(os.path.join(tmpdir, f"frame_{i:04d}.png"))
                print("Encoding MP4...")
                subprocess.run([
                    'ffmpeg', '-y', '-framerate', str(fps),
                    '-i', os.path.join(tmpdir, 'frame_%04d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                    '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2',
                    args.mp4
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"Saved animation to {args.mp4}")
        return

    print("Applying conformal map...")
    result = apply_conformal_map(img_array, mapping, output_scale=args.scale)
    output_img = Image.fromarray(result)
    save_kwargs = {}
    out_lower = str(args.output).lower()
    if out_lower.endswith(".png"):
        if args.png_quantize and args.png_quantize > 0:
            dither = Image.Dither.NONE if args.png_no_dither else Image.Dither.FLOYDSTEINBERG
            # FASTOCTREE is fast and good enough for photographic-ish images.
            output_img = output_img.quantize(colors=args.png_quantize, method=Image.Quantize.FASTOCTREE, dither=dither)
        if args.png_optimize:
            save_kwargs["optimize"] = True
        if args.png_compress_level is not None:
            save_kwargs["compress_level"] = int(args.png_compress_level)

    output_img.save(args.output, **save_kwargs)
    print(f"Saved {args.mapping} mapping to {args.output}")


if __name__ == '__main__':
    main()
