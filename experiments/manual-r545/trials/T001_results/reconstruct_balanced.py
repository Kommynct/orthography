"""Reconstruct the exact full PNG from native-pixel publication pages."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("balanced_sequences.png"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "balanced_sequences_pages.json").read_text())
    full = Image.new("RGB", tuple(manifest["source_size"]))
    for item in manifest["pages"]:
        path = root / item["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("page digest mismatch: " + path.name)
        page = Image.open(path).convert("RGB")
        start, end = item["source_y_range"]
        strip = page.crop((0, item["repeated_header_pixels"], full.width, page.height))
        if strip.size != (full.width, end-start):
            raise ValueError("page dimensions mismatch")
        full.paste(strip, (0, start))
    if hashlib.sha256(full.tobytes()).hexdigest() != manifest["source_rgb_sha256"]:
        raise ValueError("reconstructed pixel digest mismatch")
    full.save(args.output)
    if hashlib.sha256(args.output.read_bytes()).hexdigest() != manifest["source_sha256"]:
        raise ValueError("PNG encoding differs; exact pixels preserved, use declared Pillow version")
    print(json.dumps({"output":str(args.output),"source_sha256":manifest["source_sha256"],"exact":True}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("reconstruct-balanced: " + str(error).replace("\n", " "), file=sys.stderr)
        raise SystemExit(2)
