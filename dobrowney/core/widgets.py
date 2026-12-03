"""Colours, fonts, text wrapping and buttons."""
from __future__ import annotations

from typing import Callable

import pygame

INK = (58, 40, 24)
PAPER = (238, 224, 192)
PAPER_DARK = (218, 198, 158)
PANEL = (246, 236, 212)
EDGE = (150, 120, 80)
ACCENT = (150, 45, 30)
MUTED = (125, 105, 80)
GOOD = (70, 120, 55)
FAIR = (190, 150, 40)
BAD = (170, 60, 40)
WATER = (80, 120, 160)
DISABLED = (175, 160, 135)

_fonts: dict[tuple[int, bool], pygame.font.Font] = {}

TEXT_SIZES = {"normal": 1.0, "large": 1.15}    # the settings screen's choices
_text_scale = 1.0


def set_text_size(name: str) -> None:
    """Make every text bigger (or back to normal). Unknown names mean normal."""
    global _text_scale
    _text_scale = TEXT_SIZES.get(name, 1.0)
    _fonts.clear()


def text_size() -> str:
    return next((k for k, v in TEXT_SIZES.items() if v == _text_scale), "normal")


# the old-paper look: DejaVu Serif on Linux (fonts-dejavu-core); Georgia or Times on
# Windows and macOS (the downloads, #40); pygame's own font if none is found
SERIFS = "dejavuserif,liberationserif,freeserif,georgia,timesnewroman,times,serif"


def font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _fonts:
        size = round(size * _text_scale)
        name = pygame.font.match_font(SERIFS, bold=bold)
        _fonts[key] = pygame.font.Font(name, size) if name else pygame.font.Font(None, size + 6)
    return _fonts[key]


def wrap(text: str, f: pygame.font.Font, width: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split(" "):
            trial = f"{line} {word}".strip()
            if f.size(trial)[0] <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return lines


def text(surf: pygame.Surface, s: str, pos: tuple[int, int], size: int = 20,
         color=INK, bold: bool = False, width: int | None = None,
         center: bool = False, line_gap: int = 4) -> int:
    """Draw (wrapped) text; returns the height used."""
    f = font(size, bold)
    lines = wrap(s, f, width) if width else s.split("\n")
    x, y = pos
    for line in lines:
        img = f.render(line, True, color)
        surf.blit(img, (x - img.get_width() // 2, y) if center else (x, y))
        y += f.get_linesize() + line_gap - 4
    return y - pos[1]


def text_height(s: str, size: int, width: int, bold: bool = False, line_gap: int = 4) -> int:
    """The height text() would use for the same wrapped text."""
    f = font(size, bold)
    return len(wrap(s, f, width)) * (f.get_linesize() + line_gap - 4)


def panel(surf: pygame.Surface, rect: pygame.Rect, fill=PANEL) -> None:
    pygame.draw.rect(surf, fill, rect, border_radius=6)
    pygame.draw.rect(surf, EDGE, rect, 2, border_radius=6)


class Button:
    def __init__(self, rect, label: str, on_click: Callable[[], None] | None,
                 enabled: bool = True, size: int = 19, hint: str = "", key: str = "",
                 detail: str = ""):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled and on_click is not None
        self.size = size
        self.hint = hint          # shown under the label when disabled
        self.key = key            # stable name, for tests
        self.selected = False     # the chosen one of a set of choices
        self.detail = detail      # a second, smaller line (when the button is tall enough)

    def draw(self, surf: pygame.Surface, mouse: tuple[int, int]) -> None:
        hover = self.enabled and self.rect.collidepoint(mouse)
        fill = (255, 248, 230) if hover else (PANEL if self.enabled else PAPER_DARK)
        if self.selected:
            fill = (250, 222, 180)
        pygame.draw.rect(surf, fill, self.rect, border_radius=6)
        pygame.draw.rect(surf, ACCENT if hover or self.selected else (
            EDGE if self.enabled else DISABLED), self.rect, 3 if self.selected else 2,
            border_radius=6)
        color = INK if self.enabled else MUTED
        f = font(self.size, bold=self.enabled)
        label = self.label
        while f.size(label)[0] > self.rect.w - 16 and len(label) > 4:
            label = label[:-2]
            if not label.endswith("…"):
                label = label.rstrip() + "…"
        img = f.render(label, True, color)
        y = self.rect.centery - img.get_height() // 2
        second = (self.hint, BAD) if self.hint and not self.enabled else (
            (self.detail, MUTED) if self.detail else None)
        if second and self.rect.h >= 40:
            y = self.rect.y + 3
            h = font(14).render(second[0], True, second[1])
            surf.blit(h, (self.rect.centerx - h.get_width() // 2,
                          self.rect.bottom - h.get_height() - 3))
        surf.blit(img, (self.rect.centerx - img.get_width() // 2, y))      # centred

    def click(self, pos) -> bool:
        if self.enabled and self.rect.collidepoint(pos):
            self.on_click()
            return True
        return False


class TextField:
    """A one-line text box (with wrapping display when tall)."""
    def __init__(self, rect, value: str = "", limit: int = 24, size: int = 22):
        self.rect = pygame.Rect(rect)
        self.value = value
        self.limit = limit
        self.size = size
        self.focus = False

    def event(self, e: pygame.event.Event) -> bool:
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.focus = self.rect.collidepoint(e.pos)
            return self.focus
        if not self.focus:
            return False
        if e.type == pygame.TEXTINPUT:
            self.value = (self.value + e.text)[: self.limit]
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_BACKSPACE:
            self.value = self.value[:-1]
            return True
        return False

    def draw(self, surf: pygame.Surface) -> None:
        pygame.draw.rect(surf, (255, 252, 240), self.rect, border_radius=4)
        pygame.draw.rect(surf, ACCENT if self.focus else EDGE, self.rect, 2, border_radius=4)
        caret = "|" if self.focus and pygame.time.get_ticks() // 500 % 2 else ""
        text(surf, self.value + caret, (self.rect.x + 8, self.rect.y + 6), self.size,
             width=self.rect.w - 16)


def health_word(h: int) -> tuple[str, tuple[int, int, int]]:
    if h <= 0:
        return "died", MUTED
    if h >= 70:
        return "good", GOOD
    if h >= 40:
        return "fair", FAIR
    if h >= 20:
        return "poor", BAD
    return "very poor", BAD
