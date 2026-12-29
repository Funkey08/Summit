"""Play a summit-looks/2 phase exactly as the app composes it (layers.compose) into an MP4.

usage: look_video.py LOOKDIR PHASE OUT.mp4 [seconds] [fps] [scale] [t0]
"""
import os
import subprocess
import sys


REPO_LOOKS = os.path.join(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_LOOKS)
import layers  # noqa: E402

d, phase, out = sys.argv[1], sys.argv[2], sys.argv[3]
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 36.0
fps = int(sys.argv[5]) if len(sys.argv) > 5 else 30
scale = float(sys.argv[6]) if len(sys.argv) > 6 else 0.75
t0 = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
doc = layers.load(d)
W, H = round(2560 * scale), round(1640 * scale)
ff = os.environ.get("FFMPEG") or os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")
if not os.path.exists(ff):   # e.g. Windows: ffmpeg from winget on PATH
    import shutil
    ff = shutil.which("ffmpeg") or ff
p = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                      "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                      "-movflags", "+faststart", out], stdin=subprocess.PIPE)
n = int(round(secs * fps))
for i in range(n):
    im = layers.compose(d, phase, t0 + i / fps, scale=scale, route=False, doc=doc).convert("RGB")
    p.stdin.write(im.tobytes())
p.stdin.close()
p.wait()
print(out, n, "frames")
