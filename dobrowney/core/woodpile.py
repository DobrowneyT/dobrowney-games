"""Stacking firewood against the clock (rules only, no pygame): any game can use it.

A rack between two posts, seen from the side, COLS spaces wide and ROWS high. Split logs
come one at a time, 1 to 3 spaces long. The player picks where along the rack to lay
each one; it drops and rests on the highest log beneath it, so a long log laid over a dip
leaves a gap underneath. Buyers measure firewood by the space it fills, so a stack full of
gaps is cheating them: a neat, full stack pays more.

    stack = Stack(random.Random(1))
    stack.landing(col)            # the row the current log would rest on (None: no room)
    stack.drop(col)               # lay it there
    stack.step(dt)                # the clock
    stack.done, stack.score()     # 0..1: how full times how neat
    pay_factor(stack.score())     # what that does to the pay (1.0 is an ordinary day)
"""
from __future__ import annotations

import random

COLS = 10
ROWS = 6
TIME_LIMIT = 75.0               # seconds
LENGTHS = (1, 2, 3)
WEIGHTS = (2, 3, 2)             # how often each length comes


class Stack:
    def __init__(self, rng: random.Random | None = None, cols: int = COLS, rows: int = ROWS,
                 time_limit: float = TIME_LIMIT):
        self.rng = rng or random.Random()
        self.cols, self.rows = cols, rows
        self.time_limit = time_limit
        self.grid = [[False] * cols for _ in range(rows)]      # grid[row][col], row 0: bottom
        self.logs: list[tuple[int, int, int]] = []             # (row, col, length) laid
        self.queue = [self._new() for _ in range(2)]           # the log in hand, then next
        self.time = 0.0
        self._fit()

    def _new(self) -> int:
        return self.rng.choices(LENGTHS, WEIGHTS)[0]

    @property
    def current(self) -> int:
        return self.queue[0]

    @property
    def next(self) -> int:
        return self.queue[1]

    def top(self, col: int) -> int:
        """How high the stack is in this column (the first empty row above the last log)."""
        for r in range(self.rows - 1, -1, -1):
            if self.grid[r][col]:
                return r + 1
        return 0

    def landing(self, col: int, length: int | None = None) -> int | None:
        length = length or self.current
        if col < 0 or col + length > self.cols:
            return None
        row = max(self.top(c) for c in range(col, col + length))
        return row if row < self.rows else None

    def place_for(self, col: int) -> int:
        """Where the current log goes when the player points at column `col`: centred on
        it, kept inside the rack."""
        return max(0, min(self.cols - self.current, col - (self.current - 1) // 2))

    def fits(self, length: int) -> bool:
        return any(self.landing(c, length) is not None for c in range(self.cols - length + 1))

    def _fit(self) -> None:
        """A log too long for any space left is set aside for a shorter one."""
        while self.queue[0] > 1 and not self.fits(self.queue[0]):
            self.queue[0] -= 1

    @property
    def full(self) -> bool:
        return all(self.top(c) == self.rows for c in range(self.cols))

    @property
    def done(self) -> bool:
        return self.time >= self.time_limit or not self.fits(1)

    def drop(self, col: int) -> bool:
        """Lay the current log with its left end at `col`; False if it doesn't go there."""
        if self.done:
            return False
        row = self.landing(col)
        if row is None:
            return False
        n = self.current
        for c in range(col, col + n):
            self.grid[row][c] = True
        self.logs.append((row, col, n))
        self.queue = [self.queue[1], self._new()]
        self._fit()
        return True

    def step(self, dt: float) -> None:
        if not self.done:
            self.time = min(self.time_limit, self.time + dt)

    @property
    def time_left(self) -> float:
        return max(0.0, self.time_limit - self.time)

    # ---- how good is it ----------------------------------------------------------------
    @property
    def filled(self) -> int:
        return sum(row.count(True) for row in self.grid)

    @property
    def gaps(self) -> int:
        """Empty spaces with wood above them."""
        return sum(self.top(c) - sum(self.grid[r][c] for r in range(self.rows))
                   for c in range(self.cols))

    def fullness(self) -> float:
        return self.filled / (self.cols * self.rows)

    def neatness(self) -> float:
        return self.filled / (self.filled + self.gaps) if self.filled else 1.0

    def score(self) -> float:
        return round(self.fullness() * self.neatness(), 3)


def pay_factor(score: float) -> float:
    """A perfect stack pays 40% more than an ordinary day; a poor one less."""
    return round(0.6 + 0.8 * max(0.0, min(1.0, score)), 3)


def verdict(score: float) -> str:
    if score >= 0.9:
        return "A perfect stack! Not a gap anywhere."
    if score >= 0.7:
        return "A good, solid stack."
    if score >= 0.45:
        return "Not bad, but the buyer will pay for less wood."
    return "A wobbly, gappy stack. The buyer pays for less wood."
