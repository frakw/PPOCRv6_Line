"""New pieces from real ones, with the colour behind the words and the colour of the words
changed: the same letters, drawn by the same app, on a bubble or a background it was not
collected on. The label stays what it was.

As a step while training (one picture in, one out):

    from recolour import recolour
    picture, family = recolour(picture, random.Random())

Or beforehand, a folder of pieces (data.jsonl and crops/, as the collect scripts write them)
into another of the same form, each row with the family it was coloured as and the piece it
came from:

    python collect/recolour.py <folder of pieces> <out folder> [--each 2] [--seed 1] [--family navy]
    python collect/recolour.py --families

A piece is taken apart into how much of each dot is the words (0 to 1, the smooth edges of
the letters included), the colour behind and the colour of the words; what is neither, an
emoji mostly, keeps its own colours. Then it is put together again with two other colours,
far enough apart in lightness to be read (a contrast of 4.5 or more, as for text on screens).
Pieces whose background is not one colour (a picture behind the chat) are given back as None.
"""

import argparse
import colorsys
import json
import os
import random
import sys

import numpy
from PIL import Image

# name: (hue range in degrees or None for grey, saturation range, lightness range, which words)
FAMILIES = {
    # dark words on light
    "white": (None, (0, 0), (0.96, 1.0), "dark"),
    "light grey": (None, (0, 0.04), (0.82, 0.94), "dark"),
    "light green": ((85, 150), (0.45, 0.9), (0.70, 0.86), "dark"),
    "light blue": ((190, 230), (0.4, 0.9), (0.74, 0.90), "dark"),
    "light yellow": ((40, 62), (0.5, 1.0), (0.74, 0.90), "dark"),
    "light pink": ((320, 358), (0.4, 0.9), (0.80, 0.92), "dark"),
    "light purple": ((250, 290), (0.3, 0.8), (0.80, 0.92), "dark"),
    "light orange": ((15, 38), (0.5, 1.0), (0.74, 0.88), "dark"),
    # light words on dark
    "black": (None, (0, 0), (0.0, 0.07), "light"),
    "dark grey": (None, (0, 0.06), (0.10, 0.26), "light"),
    "navy": ((205, 245), (0.35, 0.9), (0.10, 0.28), "light"),
    "dark green": ((95, 165), (0.3, 0.9), (0.10, 0.24), "light"),
    "dark red": ((340, 380), (0.35, 0.8), (0.12, 0.28), "light"),
    "dark purple": ((255, 300), (0.3, 0.8), (0.12, 0.28), "light"),
    # in between: whichever words can be read
    "strong": ((0, 360), (0.55, 1.0), (0.36, 0.60), "either"),
    "mid grey": (None, (0, 0.05), (0.36, 0.60), "either"),
}


def luminance(colour):
    c = numpy.asarray(colour, float) / 255
    c = numpy.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def colours(family, rng):
    """A colour behind and a colour of the words, of a family."""
    hue, saturation, lightness, words = FAMILIES[family]
    for _ in range(200):
        h = rng.uniform(*hue) % 360 / 360 if hue else rng.random()
        behind = [255 * v for v in colorsys.hls_to_rgb(h, rng.uniform(*lightness), rng.uniform(*saturation))]
        which = words if words != "either" else rng.choice(["dark", "light"])
        if which == "dark":
            # black mostly, sometimes a dark shade of some colour (a link, a name)
            front = [255 * v for v in colorsys.hls_to_rgb(rng.random(), rng.uniform(0.0, 0.22), rng.uniform(0, 0.9) if rng.random() < 0.3 else 0)]
        else:
            front = [255 * v for v in colorsys.hls_to_rgb(rng.random(), rng.uniform(0.86, 1.0), rng.uniform(0, 0.9) if rng.random() < 0.3 else 0)]
        if contrast(behind, front) >= 4.5:
            return numpy.array(behind), numpy.array(front)
    return None


def commonest(dots):
    """The colour most dots have, to within a few steps."""
    keys = (dots.astype(int) // 6) @ [10000, 100, 1]
    values, counts = numpy.unique(keys, return_counts=True)
    best = values[counts.argmax()]
    return dots[keys == best].mean(0), counts.max() / len(keys)


def apart(picture):
    """(how much of each dot is the words, how much is neither, colour behind, colour of the
    words), or None where the background is not one colour or no words can be told."""
    a = numpy.asarray(picture.convert("RGB"), float)
    dots = a.reshape(-1, 3)
    behind, share = commonest(dots)
    if share < 0.25:
        return None
    # the frame of a piece is background: where it is not, something else is behind the words
    frame = numpy.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if (numpy.abs(frame - behind).max(1) < 24).mean() < 0.8:
        return None
    far = numpy.linalg.norm(dots - behind, axis=1)
    if far.max() < 60:
        return None
    # the words: the commonest colour among the dots far from the background
    front, of_far = commonest(dots[far >= max(60, 0.7 * numpy.percentile(far, 99.5))])
    axis = front - behind
    if numpy.linalg.norm(axis) < 60:
        return None
    much = numpy.clip((a - behind) @ axis / (axis @ axis), 0, 1)
    rest = numpy.linalg.norm(a - (behind + much[..., None] * axis), axis=2)
    other = numpy.clip((rest - 22) / 30, 0, 1)
    if (much > 0.5).mean() < 0.004 and other.mean() < 0.01:
        return None
    return much, other, behind, front


def recolour(picture, rng, family=None):
    """The picture with other colours, and the family they are of; (None, None) where the
    picture cannot be taken apart."""
    parts = apart(picture)
    if parts is None:
        return None, None
    much, other, behind, front = parts
    family = family or rng.choice(list(FAMILIES))
    pair = colours(family, rng)
    if pair is None:
        return None, None
    new_behind, new_front = pair
    a = numpy.asarray(picture.convert("RGB"), float)
    drawn = new_behind + much[..., None] * (new_front - new_behind)
    out = drawn * (1 - other[..., None]) + a * other[..., None]
    return Image.fromarray(numpy.clip(out + 0.5, 0, 255).astype("uint8")), family


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--each", type=int, default=2, help="how many new pieces from each one")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--family", action="append", help="only these (may be given more than once)")
    ap.add_argument("--families", action="store_true", help="name the families and stop")
    a = ap.parse_args()
    if a.families:
        print("\n".join(FAMILIES))
        return
    if not a.src or not a.out:
        ap.error("a folder of pieces and an out folder")
    rng = random.Random(a.seed)
    os.makedirs(a.out + "/crops", exist_ok=True)
    made = skipped = 0
    with open(a.out + "/data.jsonl", "w", encoding="utf-8") as index:
        for line in open(a.src + "/data.jsonl", encoding="utf-8"):
            row = json.loads(line)
            path = f"{a.src}/crops/{row['file']}"
            if not os.path.exists(path):
                continue
            picture = Image.open(path)
            for k in range(a.each):
                new, family = recolour(picture, rng, rng.choice(a.family) if a.family else None)
                if new is None:
                    skipped += 1
                    break
                name = f"{os.path.splitext(row['file'])[0]}_c{k}.png"
                new.save(f"{a.out}/crops/{name}")
                index.write(json.dumps(dict(row, file=name, family=family, of=row["file"]), ensure_ascii=False) + "\n")
                made += 1
    print(f"{made:7d}  pieces made", file=sys.stderr)
    print(f"{skipped:7d}  pieces that could not be taken apart, left out", file=sys.stderr)


if __name__ == "__main__":
    main()
