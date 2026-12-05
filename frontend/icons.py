"""Local image assets (no external image links). SVGs are read from ./assets and embedded as data URIs."""
import base64
import os
from functools import lru_cache

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")


@lru_cache(maxsize=None)
def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def data_uri(relpath: str, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(_read(os.path.join(ASSETS, relpath))).decode()


@lru_cache(maxsize=None)
def icon_uri(name: str, color: str = "#0a2a66") -> str:
    svg = _read(os.path.join(ASSETS, "icons", f"{name}.svg")).decode().replace("currentColor", color)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def icon(name: str, size: int = 20, color: str = "#0a2a66", cls: str = "ic") -> str:
    """<img> tag for a stroke icon recoloured to `color`."""
    return f'<img class="{cls}" alt="" width="{size}" height="{size}" src="{icon_uri(name, color)}"/>'


def logo_uri() -> str:
    return data_uri("logo.png", "image/png")


def hero_uri() -> str:
    return data_uri("hero.svg", "image/svg+xml")
