"""
Generate Android launcher icons for SatExplore.
Requires: pip install Pillow

Usage: python generate_icons.py
Outputs PNG icons to frontend/android/app/src/main/res/mipmap-*/
"""
import os
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Install Pillow: pip install Pillow")
    raise

# Icon sizes per density bucket
SIZES = {
    "mipmap-mdpi":    48,
    "mipmap-hdpi":    72,
    "mipmap-xhdpi":   96,
    "mipmap-xxhdpi":  144,
    "mipmap-xxxhdpi": 192,
}

BASE_DIR = Path(__file__).parent / "frontend/android/app/src/main/res"


def draw_icon(size: int) -> Image.Image:
    """Draw a minimal satellite icon on a dark background."""
    img = Image.new("RGBA", (size, size), "#0f1923")
    draw = ImageDraw.Draw(img)

    # Background circle
    margin = size // 8
    draw.ellipse([margin, margin, size - margin, size - margin],
                 fill="#1a3c6e", outline="#e8a020", width=max(1, size // 32))

    # Satellite body (rectangle in center)
    body_w, body_h = size // 4, size // 6
    cx, cy = size // 2, size // 2
    draw.rectangle(
        [cx - body_w // 2, cy - body_h // 2, cx + body_w // 2, cy + body_h // 2],
        fill="#e8a020",
    )

    # Solar panels (two rectangles on sides)
    panel_w, panel_h = size // 5, size // 10
    gap = body_w // 2 + size // 16
    for dx in [-gap - panel_w, gap]:
        draw.rectangle(
            [cx + dx, cy - panel_h // 2, cx + dx + panel_w, cy + panel_h // 2],
            fill="#3a6bc4",
            outline="#5a8be4",
            width=max(1, size // 64),
        )

    # Antenna line
    draw.line(
        [(cx, cy - body_h // 2), (cx + size // 6, cy - body_h // 2 - size // 8)],
        fill="#e8a020",
        width=max(1, size // 48),
    )

    return img


def main():
    for density, size in SIZES.items():
        out_dir = BASE_DIR / density
        out_dir.mkdir(parents=True, exist_ok=True)

        icon = draw_icon(size)
        icon.save(str(out_dir / "ic_launcher.png"), "PNG")
        icon.save(str(out_dir / "ic_launcher_round.png"), "PNG")
        print(f"  Generated {density}/ic_launcher.png ({size}x{size})")

    print("\nIcons generated successfully.")


if __name__ == "__main__":
    main()
