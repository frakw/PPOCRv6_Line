"""The lines of a message found in its picture without a model.

A message in a chat is drawn on a bubble of one colour, so the rows between two lines of
text are blank: they are where the lines are cut. What is not the bubble (its frame, the
wallpaper past its round corners) is left out first.
"""
import numpy


def runs_of(flags):
    """The stretches of true in a row of flags, as [start, end)."""
    out = []; start = None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None: start = i
        if not f and start is not None: out.append([start, i]); start = None
    return out


def bubble_colour(a):
    """The commonest colour of a picture (an array of RGB), to within 8."""
    q = (a // 8).reshape(-1, 3); k = numpy.bincount(q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]).argmax()
    return numpy.array([k // 1024, k // 32 % 32, k % 32]) * 8 + 4


def ink_of(picture):
    """Where a picture is not of the bubble's colour, without the frame of the bubble."""
    a = numpy.asarray(picture.convert('RGB')).astype(int)
    ink = numpy.abs(a - bubble_colour(a)).max(axis=2) > 48
    h, w = ink.shape; clear = ~ink
    frame = ink.mean(axis=0) > 0.6  # columns drawn on nearly all the way down: the sides of the bubble
    if frame.any():
        # with a frame there are corners too: from each side inwards, up to the first pixel of the bubble
        left = numpy.where(clear.any(axis=1), clear.argmax(axis=1), w)
        right = numpy.where(clear.any(axis=1), w - clear[:, ::-1].argmax(axis=1), 0)
        edge = max(4, w // 12); cols = numpy.arange(w)[None, :]
        corner = (cols < numpy.minimum(left, edge)[:, None]) | (cols >= numpy.maximum(right, w - edge)[:, None])
        ink = ink & ~frame[None, :] & ~corner
    return ink


def lines_of(picture, step):
    """The lines of a message from the top down, each as (left, top, right, bottom).

    `step` is about how far one line is below the one before, in pixels: it only says how
    small a gap or a stroke is; the lines need not be that far apart.
    """
    ink = ink_of(picture); drawn = ink.sum(axis=1)
    runs = runs_of(drawn > 0)
    runs = [r for r in runs if not (r[1] - r[0] <= 3 and (r[0] == 0 or r[1] == len(drawn)))]  # what is left of the frame
    merged = []
    for r in runs:  # a gap far smaller than a line is inside one (the dot of an i, the strokes of 二)
        if merged and r[0] - merged[-1][1] <= 0.12 * step: merged[-1][1] = r[1]
        else: merged.append(r)
    runs = merged; changed = True
    while changed:  # a low stretch (a stroke, a mark) belongs to the nearer line, if it fits in it
        changed = False
        for i, r in enumerate(runs):
            if r[1] - r[0] >= 0.35 * step or len(runs) == 1: continue
            near = [(r[0] - runs[i - 1][1], i - 1)] if i else []
            if i + 1 < len(runs): near.append((runs[i + 1][0] - r[1], i + 1))
            gap, j = min(near)
            if gap <= 0.3 * step and max(r[1], runs[j][1]) - min(r[0], runs[j][0]) <= 1.25 * step:
                runs[min(i, j)] = [min(r[0], runs[j][0]), max(r[1], runs[j][1])]; del runs[max(i, j)]; changed = True; break
    cut = []
    for a, b in runs:  # lines that touch: cut where least is drawn, near each even share
        n = max(1, round((b - a) / step))
        if b - a <= 1.6 * step or n == 1: cut.append((a, b)); continue
        at = [a]
        for k in range(1, n):
            mid = a + (b - a) * k / n; lo, hi = int(mid - step / 4), int(mid + step / 4)
            at.append(lo + int(drawn[lo:hi].argmin()))
        at.append(b); cut += list(zip(at, at[1:]))
    boxes = []
    for a, b in cut:
        cols = numpy.nonzero(ink[a:b].any(axis=0))[0]
        if len(cols): boxes.append((int(cols[0]), a, int(cols[-1]) + 1, b))
    return boxes


def pieces_of(picture, boxes, step):
    """Each line as a picture of its own: cut in the middle of the gaps to its neighbours."""
    rgb = picture.convert('RGB'); out = []; room = int(step * 0.3)
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        top = (boxes[i - 1][3] + y0) // 2 if i else max(0, y0 - room)
        bottom = (y1 + boxes[i + 1][1]) // 2 if i + 1 < len(boxes) else min(rgb.height, y1 + room)
        out.append(rgb.crop((max(0, x0 - room), top, min(rgb.width, x1 + room), bottom)))
    return out
