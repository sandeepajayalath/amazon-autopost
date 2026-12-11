"""Branded post graphics. No Amazon product photos are used: without the
Product Advertising API, Amazon's images may not be copied. An item may name
its own photo (one you took) in its "image" field."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PIN_SIZE = (1000, 1500)   # Pinterest 2:3
IG_SIZE = (1080, 1350)    # Instagram 4:5 (taller images are refused)

_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # GitHub runner
    "C:/Windows/Fonts/arialbd.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "DejaVuSans-Bold.ttf",
]


def _font(size):
    for path in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _wrap(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _fit_text(draw, text, max_width, max_lines, start, minimum):
    size = start
    while size > minimum:
        font = _font(size)
        lines = _wrap(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
        size -= 4
    font = _font(minimum)
    return font, _wrap(draw, text, font, max_width)[:max_lines]


def _centered(draw, y, lines, font, width, fill, spacing=1.2):
    step = int(font.size * spacing)
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(((width - w) / 2, y), line, font=font, fill=fill)
        y += step
    return y


def make_graphic(item, cfg, size, out_path, call_to_action, root):
    W, H = size
    colors = cfg["colors"]
    img = Image.new("RGB", size, colors["background"])
    d = ImageDraw.Draw(img)
    margin = int(W * 0.08)
    text_w = W - 2 * margin

    # Top: niche label with accent underline
    label_font = _font(int(W * 0.04))
    label = (item.get("category") or cfg["niche"]).upper()
    y = _centered(d, int(H * 0.06), [label], label_font, W, colors["accent"])
    d.rectangle([W / 2 - 60, y + 4, W / 2 + 60, y + 10], fill=colors["accent"])
    y += int(H * 0.05)

    # Optional own photo
    photo = (item.get("image") or "").strip()
    if photo and (root / photo).is_file():
        pic = Image.open(root / photo).convert("RGB")
        pic.thumbnail((text_w, int(H * 0.38)))
        img.paste(pic, ((W - pic.width) // 2, y))
        y += pic.height + int(H * 0.04)
        title_lines_max = 3
    else:
        y = max(y, int(H * 0.22))
        title_lines_max = 5

    title_font, title_lines = _fit_text(d, item["title"], text_w, title_lines_max,
                                        int(W * 0.1), int(W * 0.05))
    y = _centered(d, y, title_lines, title_font, W, colors["text"])
    y += int(H * 0.03)

    hook_font, hook_lines = _fit_text(d, item.get("hook", ""), text_w, 3,
                                      int(W * 0.05), int(W * 0.035))
    _centered(d, y, hook_lines, hook_font, W, colors["text"], spacing=1.3)

    # Bottom: call-to-action pill, handle, disclosure
    cta_font = _font(int(W * 0.045))
    cta_w = d.textlength(call_to_action, font=cta_font) + 80
    cta_h = int(cta_font.size * 2)
    top = int(H * 0.80)
    d.rounded_rectangle([(W - cta_w) / 2, top, (W + cta_w) / 2, top + cta_h],
                        radius=cta_h // 2, fill=colors["accent"])
    d.text((W / 2, top + cta_h / 2), call_to_action, font=cta_font,
           fill=colors["background"], anchor="mm")
    small = _font(int(W * 0.03))
    d.text((W / 2, int(H * 0.92)), cfg["brand_handle"], font=small,
           fill=colors["text"], anchor="mm")
    d.text((W - margin / 2, H - margin / 2), "#ad", font=small,
           fill=colors["text"], anchor="rs")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG", optimize=True)
    return out_path
