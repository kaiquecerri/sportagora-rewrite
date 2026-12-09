"""Gera imagens de teste em memória."""
from io import BytesIO

from PIL import Image

_COLORS = {"RGB": (200, 30, 40), "RGBA": (200, 30, 40, 255), "1": 0}


def make_image(
    fmt: str = "PNG",
    size: tuple[int, int] = (300, 200),
    mode: str = "RGB",
    color=None,
    **save_kwargs,
) -> bytes:
    out = BytesIO()
    Image.new(mode, size, _COLORS[mode] if color is None else color).save(out, format=fmt, **save_kwargs)
    return out.getvalue()
