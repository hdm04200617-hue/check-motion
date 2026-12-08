# check-motion

Find dead / frozen segments in a video, second by second.

Long-form video often feels "boring" not because nothing happens, but because the picture barely changes except for the subtitles. `ffmpeg`'s `freezedetect` misses that case — it only flags pixels that are *exactly* frozen. This tool measures the mean frame difference per second and flags seconds that are *almost* still.

Built for my history map videos (Douyin account 「沙盘看古今」), where a still map with changing subtitles was killing retention. It is now a QC gate in that pipeline: still seconds ≤ 15%, no continuous still interval ≥ 3s.

## Install

Requires `ffmpeg`, Python 3, `pillow`, `numpy`:

```bash
pip install -r requirements.txt
```

## Usage

```bash
python3 check_motion.py video.mp4
```

Example output (real run on a 23-second opening render):

```
total seconds: 23, almost-still seconds: 7 (30%)
continuous still intervals >= 3s (seconds): none
verdict: FAIL -- still seconds should be <= 15% and no continuous still interval >= 3s
```

How it works: extracts 1 frame per second (scaled to 270px wide, then 135×76 grayscale), computes the mean absolute difference between consecutive seconds, and treats a second as "still" when the difference is < 2.0. Use `--threshold` to tune that cut-off.

## Why it exists

On the first 60 seconds of one episode, `freezedetect` found 1 frozen spot. This tool found 52% of seconds almost still, with 7 intervals over 3 seconds — which matched what viewers actually felt ("the picture doesn't move"). After reworking the visuals with the same script as the gate, still seconds fell to 25% and the ≥3s intervals fell to 1. That is the number I now check before publishing.

## License

MIT
