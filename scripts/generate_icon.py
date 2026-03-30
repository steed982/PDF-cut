from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parent.parent
ICONSET_DIR = ROOT / "packaging" / "AppIcon.iconset"
MASTER_PATH = ROOT / "packaging" / "AppIcon-master.png"


def rounded_rectangle_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=255)
    return mask


def draw_master_icon() -> Image.Image:
    size = 1024
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)

    for y in range(size):
        ratio = y / size
        r = int(232 + (210 - 232) * ratio)
        g = int(237 + (220 - 237) * ratio)
        b = int(245 + (232 - 245) * ratio)
        draw.line((0, y, size, y), fill=(r, g, b, 255), width=1)

    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.ellipse((70, 80, 760, 720), fill=(255, 255, 255, 68))
    overlay_draw.ellipse((360, 320, 980, 940), fill=(201, 216, 238, 40))
    base = Image.alpha_composite(base, overlay)

    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.rounded_rectangle((164, 150, 860, 892), radius=164, fill=(73, 87, 109, 76))
    shadow = shadow.filter(ImageFilter.GaussianBlur(34))

    panel = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    panel_draw = ImageDraw.Draw(panel)
    panel_draw.rounded_rectangle((156, 118, 868, 886), radius=170, fill=(246, 248, 252, 255))
    panel_draw.rounded_rectangle((156, 118, 868, 886), radius=170, outline=(212, 218, 230, 255), width=2)

    sheen = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sheen_draw = ImageDraw.Draw(sheen)
    sheen_draw.rounded_rectangle((184, 134, 840, 462), radius=148, fill=(255, 255, 255, 82))
    panel = Image.alpha_composite(panel, sheen)

    card = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    card_draw = ImageDraw.Draw(card)
    card_draw.rounded_rectangle((238, 184, 786, 812), radius=72, fill=(255, 255, 255, 255))
    card_draw.rounded_rectangle((238, 184, 786, 812), radius=72, outline=(219, 224, 234, 255), width=4)
    card_draw.rounded_rectangle((238, 184, 786, 284), radius=72, fill=(78, 144, 231, 255))
    card_draw.rectangle((238, 236, 786, 284), fill=(78, 144, 231, 255))

    for y in range(352, 692, 76):
        card_draw.rounded_rectangle((320, y, 690, y + 18), radius=9, fill=(215, 221, 230, 255))
    card_draw.rounded_rectangle((320, 718, 548, 736), radius=9, fill=(226, 231, 239, 255))

    crop = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(crop)
    blue = (32, 106, 214, 255)
    cdraw.rounded_rectangle((286, 322, 420, 360), radius=18, fill=blue)
    cdraw.rounded_rectangle((286, 322, 324, 496), radius=18, fill=blue)
    cdraw.rounded_rectangle((602, 634, 738, 672), radius=18, fill=blue)
    cdraw.rounded_rectangle((700, 500, 738, 672), radius=18, fill=blue)

    cdraw.rounded_rectangle((470, 440, 548, 518), radius=39, fill=(255, 255, 255, 255), outline=(193, 199, 210, 255), width=10)
    cdraw.line((510, 380, 510, 588), fill=(122, 130, 143, 255), width=16)
    cdraw.line((442, 448, 578, 558), fill=(255, 149, 57, 255), width=22)
    cdraw.line((578, 448, 442, 558), fill=(255, 149, 57, 255), width=22)
    cdraw.line((442, 448, 578, 558), fill=(255, 203, 140, 120), width=8)
    cdraw.line((578, 448, 442, 558), fill=(255, 203, 140, 120), width=8)

    composed = Image.alpha_composite(shadow, panel)
    composed = Image.alpha_composite(composed, card)
    composed = Image.alpha_composite(composed, crop)

    image = Image.alpha_composite(base, composed)
    mask = rounded_rectangle_mask(size, 220)
    final_icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    final_icon.paste(image, (0, 0), mask)
    return final_icon


def save_iconset(master: Image.Image) -> None:
    ICONSET_DIR.mkdir(parents=True, exist_ok=True)
    sizes = {
        "icon_16x16.png": 16,
        "icon_16x16@2x.png": 32,
        "icon_32x32.png": 32,
        "icon_32x32@2x.png": 64,
        "icon_128x128.png": 128,
        "icon_128x128@2x.png": 256,
        "icon_256x256.png": 256,
        "icon_256x256@2x.png": 512,
        "icon_512x512.png": 512,
        "icon_512x512@2x.png": 1024,
    }
    for name, size in sizes.items():
        resized = master.resize((size, size), Image.Resampling.LANCZOS)
        resized.save(ICONSET_DIR / name)


def main() -> None:
    master = draw_master_icon()
    MASTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    master.save(MASTER_PATH)
    save_iconset(master)
    print(ICONSET_DIR)


if __name__ == "__main__":
    main()
