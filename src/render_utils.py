import random
from PIL import ImageFont

_FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def get_font(size, bold=True):
    path = _FONT_BOLD if bold else _FONT_REGULAR
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def wrap_text(draw, text, font, max_width):
    """Word-wrap `text` to fit within `max_width` pixels for the given font."""
    words = text.split()
    if not words:
        return [""]
    lines, current = [], []
    for w in words:
        trial = ' '.join(current + [w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] > max_width and current:
            lines.append(' '.join(current))
            current = [w]
        else:
            current.append(w)
    if current:
        lines.append(' '.join(current))
    return lines


def draw_wrapped_text(draw, text, font, box_x, box_y_center, box_width,
                       fill=(255, 255, 255), shadow=(0, 0, 0), line_spacing=1.3,
                       align_center=True):
    """Word-wrap and draw `text` centered vertically around `box_y_center`.
    Returns the y-coordinate just below the last line drawn."""
    lines = wrap_text(draw, text, font, box_width)
    line_height = int(getattr(font, "size", 40) * line_spacing)
    total_height = line_height * len(lines)
    y = box_y_center - total_height // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        x = box_x + (box_width - w) // 2 if align_center else box_x
        if shadow:
            draw.text((x + 3, y + 3), line, font=font, fill=shadow)
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def decorative_circles(draw, width, height, count=4, fill=(255, 255, 255, 25)):
    for _ in range(count):
        x = random.randint(50, max(51, width - 50))
        y = random.randint(50, max(51, height - 50))
        r = random.randint(80, 300)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=fill)
