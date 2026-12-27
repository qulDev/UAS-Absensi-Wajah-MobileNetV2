"""Worker crop privat untuk pilot offline; hanya pipe biner, tanpa simpan atau upload."""
import struct
import sys

import numpy as np
from .participant_pilot import load_local_detector


def main():
    args = sys.argv[1:]
    kind = args.pop(0) if args and args[0] in ("haar", "yunet") else "haar"
    detector, version = load_local_detector(kind)
    if args == ["--version"]:
        print(f"{version}|numpy={np.__version__}|python={'.'.join(map(str, sys.version_info[:3]))}")
        return
    if args:
        raise SystemExit(2)
    data = sys.stdin.buffer
    header = data.read(8)
    if len(header) != 8:
        raise SystemExit(2)
    width, height = struct.unpack("!II", header)
    if not 0 < width * height <= 32_000_000:
        raise SystemExit(2)
    raw = data.read(width * height * 3 + 1)
    if len(raw) != width * height * 3:
        raise SystemExit(2)
    rgb = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)
    count, crop = detector(rgb)
    out = sys.stdout.buffer
    if count == 1 and crop is not None and crop.size:
        h, w = crop.shape[:2]
        out.write(struct.pack("!III", 1, w, h))
        out.write(crop.tobytes())
    elif crop is None:
        out.write(struct.pack("!III", count, 0, 0))
    else:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
