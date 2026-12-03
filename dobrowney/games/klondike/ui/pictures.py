"""Loading the portraits once, scaled to the sizes the screens ask for."""
from __future__ import annotations

import pygame

from dobrowney.core import assets
from dobrowney.core import widgets as w

_cache: dict[tuple[str, tuple[int, int]], pygame.Surface | None] = {}


def portrait(name: str, size: tuple[int, int] = (160, 200)) -> pygame.Surface | None:
    """assets/klondike/portraits/NAME.jpg at `size`, or None if there is no such picture."""
    if not name:
        return None
    key = (name, size)
    if key not in _cache:
        try:
            img = pygame.image.load(str(assets.asset("klondike", "portraits", f"{name}.jpg")))
            if img.get_size() != size:
                img = pygame.transform.smoothscale(img, size)
            _cache[key] = img.convert() if pygame.display.get_surface() else img
        except (pygame.error, FileNotFoundError):
            _cache[key] = None
    return _cache[key]


def framed(surf: pygame.Surface, name: str, rect: pygame.Rect) -> None:
    """A portrait in a thin frame (or an empty frame when the picture is missing)."""
    img = portrait(name, rect.size)
    if img:
        surf.blit(img, rect)
    else:
        pygame.draw.rect(surf, (226, 210, 178), rect)
    pygame.draw.rect(surf, (120, 92, 60), rect, 2)


class Face(w.Button):
    """A picture to click: drawn in its frame, outlined when the mouse is on it or it is
    the chosen one."""
    def __init__(self, rect, pic: str, on_click, key: str = ""):
        super().__init__(rect, "", on_click, key=key)
        self.pic = pic

    def draw(self, surf: pygame.Surface, mouse: tuple[int, int]) -> None:
        framed(surf, self.pic, self.rect)
        if self.selected or self.rect.collidepoint(mouse):
            pygame.draw.rect(surf, w.ACCENT, self.rect.inflate(6, 6), 3 if self.selected else 2)
