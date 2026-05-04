"""Generates icon.ico used in the GUI window, taskbar, and .exe file."""

from pathlib import Path
from PIL import Image, ImageDraw


def make_frame(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background: deep indigo rounded square
    bg = (30, 40, 130)
    pad = max(1, size // 22)
    radius = size // 4
    draw.rounded_rectangle([pad, pad, size - pad - 1, size - pad - 1], radius=radius, fill=bg)

    # Camera body (white rounded rect)
    cm = size * 0.13                        # horizontal margin
    ct = size * 0.38                        # top
    cb = size * 0.80                        # bottom
    cl = cm + pad
    cr = size - cm - pad
    draw.rounded_rectangle([cl, ct, cr, cb], radius=size * 0.07, fill="white")

    # Viewfinder bump on top
    bw = size * 0.22
    bh = size * 0.11
    bx = size * 0.41
    draw.rounded_rectangle([bx, ct - bh + size * 0.01, bx + bw, ct + size * 0.03],
                           radius=size * 0.04, fill="white")

    # Lens — three concentric circles
    cx = size * 0.50
    cy = size * 0.585
    draw.ellipse(_circle(cx, cy, size * 0.20), fill=bg)
    draw.ellipse(_circle(cx, cy, size * 0.135), fill=(100, 135, 235))
    draw.ellipse(_circle(cx, cy, size * 0.07), fill=bg)

    # Flash dot (yellow)
    fx, fy, fr = size * 0.77, size * 0.455, size * 0.048
    draw.ellipse(_circle(fx, fy, fr), fill=(255, 210, 60))

    return img


def _circle(cx, cy, r):
    return [cx - r, cy - r, cx + r, cy + r]


def save_icon(output: Path) -> None:
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = [make_frame(s) for s in sizes]
    frames[0].save(
        str(output),
        format="ICO",
        sizes=[(s, s) for s in sizes],
        append_images=frames[1:],
    )
    print(f"Icone salvo: {output}")


if __name__ == "__main__":
    save_icon(Path(__file__).parent / "icon.ico")
