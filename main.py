"""Reduce P2 grayscale image width by removing low-energy vertical seams."""
import argparse
import json
import re
import sys
from pathlib import Path


def validate_image(image):
    if not image or not 1 <= len(image) <= 256 or not 1 <= len(image[0]) <= 256:
        raise ValueError("image dimensions must be 1..256")
    width = len(image[0])
    if any(len(row) != width for row in image):
        raise ValueError("image rows must have equal widths")
    if any(type(pixel) is not int or not 0 <= pixel <= 255 for row in image for pixel in row):
        raise ValueError("pixels must be integers from 0 to 255")


def parse_pgm(text):
    tokens = re.sub(r"#[^\r\n]*", "", text).split()
    if len(tokens) < 4 or tokens[0] != "P2":
        raise ValueError("expected an ASCII P2 PGM header")
    if any(not re.fullmatch(r"[0-9]+", token) for token in tokens[1:]):
        raise ValueError("PGM numeric fields must contain decimal digits")
    width, height, maximum = map(int, tokens[1:4])
    if not 1 <= width <= 256 or not 1 <= height <= 256 or not 1 <= maximum <= 255:
        raise ValueError("dimensions: 1..256; maximum pixel value: 1..255")
    if len(tokens) != 4 + width * height:
        raise ValueError("pixel count does not match dimensions")
    pixels = list(map(int, tokens[4:]))
    if any(pixel > maximum for pixel in pixels):
        raise ValueError("pixel exceeds header maximum")
    image = [pixels[start:start + width] for start in range(0, len(pixels), width)]
    return image, maximum


def energy_map(image):
    validate_image(image)
    height, width = len(image), len(image[0])
    return [[abs(image[y][min(x + 1, width - 1)] - image[y][max(x - 1, 0)]) +
             abs(image[min(y + 1, height - 1)][x] - image[max(y - 1, 0)][x])
             for x in range(width)] for y in range(height)]


def find_seam(image):
    energy = energy_map(image)
    height, width = len(image), len(image[0])
    costs = energy[0][:]
    parents = [[0] * width for _ in range(height)]
    for y in range(1, height):
        next_costs = []
        for x in range(width):
            previous = min(range(max(0, x - 1), min(width, x + 2)), key=lambda p: (costs[p], p))
            parents[y][x] = previous
            next_costs.append(energy[y][x] + costs[previous])
        costs = next_costs
    end = min(range(width), key=lambda x: (costs[x], x))
    total = costs[end]
    seam = [end]
    for y in range(height - 1, 0, -1):
        seam.append(parents[y][seam[-1]])
    seam.reverse()
    return seam, total


def remove_seam(image, seam):
    validate_image(image)
    width = len(image[0])
    if width <= 1 or len(seam) != len(image) or any(type(x) is not int or not 0 <= x < width for x in seam):
        raise ValueError("invalid seam or image width")
    if any(abs(a - b) > 1 for a, b in zip(seam, seam[1:])):
        raise ValueError("neighboring seam positions must differ by at most one")
    return [row[:x] + row[x + 1:] for row, x in zip(image, seam)]


def carve(image, count):
    validate_image(image)
    if type(count) is not int or not 1 <= count < len(image[0]):
        raise ValueError("remove count must be 1..width-1")
    result = [row[:] for row in image]
    energies = []
    for _ in range(count):
        seam, energy = find_seam(result)
        energies.append(energy)
        result = remove_seam(result, seam)
    return result, energies


def format_pgm(image, maximum=255):
    validate_image(image)
    if type(maximum) is not int or not 1 <= maximum <= 255 or any(value > maximum for row in image for value in row):
        raise ValueError("invalid maximum")
    return f"P2\n{len(image[0])} {len(image)}\n{maximum}\n" + "\n".join(" ".join(map(str, row)) for row in image) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--remove", type=int, required=True)
    args = parser.parse_args()
    try:
        with args.source.open("rb") as file:
            data = file.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("input exceeds 1 MiB")
        image, maximum = parse_pgm(data.decode("ascii"))
        result, energies = carve(image, args.remove)
        output = format_pgm(result, maximum)
        with args.output.open("x", encoding="ascii", newline="\n") as file:
            file.write(output)
        print(json.dumps({"width": len(result[0]), "height": len(result), "removed": args.remove, "seam_energies": energies}))
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
