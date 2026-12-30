#!/usr/bin/env python3
"""Build QuackLab's asset catalog from the CC BY 4.0 duckling sprite pack.

Source : Assets/free_pets_pack_frakassets/duckling-yellow/
         (Free Pets Pack by Frakassets - https://frakassets.itch.io/free-pets-pack)
Output : QuackLab/Resources/Assets.xcassets/
           - duck_idle / duck_happy / duck_walk / duck_sleep : 64px South-facing
             strips (lit + shine composited), 12 fps
           - AppIcon, LaunchMark, AccentColor, LaunchBackground

Usage: python3 Tools/prepare_assets.py   (needs Pillow)
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "Assets" / "free_pets_pack_frakassets" / "duckling-yellow"
CATALOG = ROOT / "QuackLab" / "Resources" / "Assets.xcassets"

STEM = "duckling-yellow_64px_scroller"
CELL = 64
ANIMATIONS = [("idle", "Idle"), ("happy", "Happy"), ("walk", "Walk"), ("sleep", "Sleep")]
# South-facing frame counts in the pack: Happy 8, Idle 8, Sleep 12, Walk 8.
FRAME_COUNTS = {"idle": 8, "happy": 8, "walk": 8, "sleep": 12}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def imageset(name: str, image: Image.Image, filename: str) -> None:
    folder = CATALOG / f"{name}.imageset"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / filename)
    write_json(
        folder / "Contents.json",
        {
            "images": [{"filename": filename, "idiom": "universal", "scale": "1x"}],
            "info": {"author": "xcode", "version": 1},
        },
    )


def colorset(name: str, hex_color: str) -> None:
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (0, 2, 4))
    write_json(
        CATALOG / f"{name}.colorset" / "Contents.json",
        {
            "colors": [
                {
                    "color": {
                        "color-space": "srgb",
                        "components": {
                            "alpha": "1.000",
                            "blue": f"{b:.3f}",
                            "green": f"{g:.3f}",
                            "red": f"{r:.3f}",
                        },
                    },
                    "idiom": "universal",
                }
            ],
            "info": {"author": "xcode", "version": 1},
        },
    )


def load_frames() -> tuple[Image.Image, Image.Image, dict]:
    data = json.loads((PACK / f"{STEM}.json").read_text(encoding="utf-8"))
    lit = Image.open(PACK / f"{STEM}_outline_lit.png").convert("RGBA")
    shine = Image.open(PACK / f"{STEM}_outline_shine.png").convert("RGBA")
    return lit, shine, data


def cell_box(data: dict, index: int) -> tuple[int, int, int, int]:
    f = data["frames"][index]["frame"]
    return (f["x"], f["y"], f["x"] + f["w"], f["y"] + f["h"])


def composite(lit: Image.Image, shine: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    tile = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    tile.alpha_composite(lit.crop(box))
    tile.alpha_composite(shine.crop(box))
    return tile


def build_sprites() -> dict[str, Image.Image]:
    lit, shine, data = load_frames()
    tags = {t["name"]: (t["from"], t["to"]) for t in data["meta"]["frameTags"]}
    frames: dict[str, Image.Image] = {}
    for name, tag in ANIMATIONS:
        start, end = tags[f"{tag}_South"]
        count = FRAME_COUNTS[name]
        assert end - start + 1 == count, (name, start, end)
        strip = Image.new("RGBA", (CELL * count, CELL), (0, 0, 0, 0))
        for i in range(count):
            tile = composite(lit, shine, cell_box(data, start + i))
            strip.alpha_composite(tile, (i * CELL, 0))
        imageset(f"duck_{name}", strip, f"duck_{name}.png")
        frames[name] = composite(lit, shine, cell_box(data, start))
    return frames


def build_app_icon(duck: Image.Image) -> None:
    size = 1024
    top, bottom = (255, 246, 219), (255, 214, 128)
    icon = Image.new("RGB", (size, size), top)
    px = icon.load()
    for y in range(size):
        t = y / (size - 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(size):
            px[x, y] = color
    draw = ImageDraw.Draw(icon, "RGBA")
    draw.ellipse((92, 132, 932, 972), fill=(255, 255, 255, 96))
    draw.ellipse((190, 800, 834, 900), fill=(122, 86, 30, 34))
    sprite = duck.resize((CELL * 11, CELL * 11), Image.NEAREST)
    icon.paste(sprite, ((size - sprite.width) // 2, 150), sprite)
    folder = CATALOG / "AppIcon.appiconset"
    folder.mkdir(parents=True, exist_ok=True)
    icon.save(folder / "AppIcon.png")
    write_json(
        folder / "Contents.json",
        {
            "images": [
                {"filename": "AppIcon.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}
            ],
            "info": {"author": "xcode", "version": 1},
        },
    )


def build_launch_mark(duck: Image.Image) -> None:
    mark = duck.resize((CELL * 4, CELL * 4), Image.NEAREST)
    imageset("LaunchMark", mark, "launch.png")


def main() -> None:
    frames = build_sprites()
    build_app_icon(frames["happy"])
    build_launch_mark(frames["happy"])
    colorset("AccentColor", "F2A93B")
    colorset("LaunchBackground", "FFF6DD")
    write_json(CATALOG / "Contents.json", {"info": {"author": "xcode", "version": 1}})
    print("assets written to", CATALOG)


if __name__ == "__main__":
    main()
