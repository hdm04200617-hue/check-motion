#!/usr/bin/env python3
"""check-motion: find dead / frozen segments in a video, second by second.

Long-form video often feels "boring" not because nothing happens, but
because the picture barely changes except for the subtitles. ffmpeg's
``freezedetect`` misses that case -- it only flags pixels that are
*exactly* frozen. This tool measures the mean frame difference per
second and flags seconds that are *almost* still.

Built for my history map videos (Douyin account "沙盘看古今"), where a
still map with changing subtitles was killing retention. It is now a
QC gate in that pipeline: still seconds <= 15%, no continuous still
interval >= 3s.

Usage:
    python3 check_motion.py video.mp4 [--threshold 2.0]

Requires ffmpeg, Python 3, pillow, numpy.
"""

import argparse
import glob
import os
import subprocess
import sys
import tempfile

from PIL import Image
import numpy as np

STILL_THRESHOLD = 2.0  # mean abs pixel diff (0-255, 135x76 gray) below this = still


def per_second_diffs(video_path):
    """Return a list of mean abs frame diffs between consecutive seconds."""
    with tempfile.TemporaryDirectory() as tmp:
        pattern = os.path.join(tmp, "f_%04d.png")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", video_path,
             "-vf", "fps=1,scale=270:-2", pattern],
            check=True,
        )
        frames = sorted(glob.glob(os.path.join(tmp, "f_*.png")))
        diffs = []
        prev = None
        for frame_path in frames:
            gray = np.asarray(
                Image.open(frame_path).convert("L").resize((135, 76)),
                dtype=float,
            )
            if prev is not None:
                diffs.append(float(np.abs(gray - prev).mean()))
            prev = gray
        return diffs


def still_intervals(still_seconds, min_length=3):
    """Group consecutive still seconds into intervals of >= min_length."""
    intervals = []
    run = []
    for second in still_seconds:
        if run and second == run[-1] + 1:
            run.append(second)
        else:
            if len(run) >= min_length:
                intervals.append((run[0], run[-1]))
            run = [second]
    if len(run) >= min_length:
        intervals.append((run[0], run[-1]))
    return intervals


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("video", help="video file to check")
    parser.add_argument("--threshold", type=float, default=STILL_THRESHOLD,
                        help="mean frame diff below this counts as still "
                             "(default: %(default)s)")
    args = parser.parse_args()

    if not os.path.exists(args.video):
        print(f"file not found: {args.video}", file=sys.stderr)
        return 1

    diffs = per_second_diffs(args.video)
    still = [i + 1 for i, diff in enumerate(diffs) if diff < args.threshold]
    intervals = still_intervals(still)

    total = len(diffs)
    share = len(still) / max(total, 1)
    print(f"total seconds: {total}, almost-still seconds: {len(still)} ({share:.0%})")
    print("continuous still intervals >= 3s (seconds):",
          intervals if intervals else "none")
    if share > 0.15 or intervals:
        print("verdict: FAIL -- still seconds should be <= 15% and no "
              "continuous still interval >= 3s")
        return 1
    print("verdict: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
