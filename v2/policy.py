"""Fit one judge's risk table and replay review queues without evaluation labels."""

from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from typing import Callable, Iterable, Mapping, Optional

POLICIES = ("learned", "random", "confidence", "none", "all", "raw")
Ranks = tuple[dict[str, int], dict[str, int]]


@dataclass(frozen=True)
class Visible:
    record: str
    confidence: int
    tie: bool

    def __post_init__(self):
        if type(self.confidence) is not int or not 1 <= self.confidence <= 5:
            raise ValueError("Confidence must be an integer from 1 to 5")
        if type(self.tie) is not bool:
            raise ValueError("Missing or invalid original tie status")


@dataclass(frozen=True)
class Training:
    case: Visible
    miss: bool
    flip: Optional[bool]


@dataclass(frozen=True)
class Cell:
    risk: float
    changed: float
    stable: float
    availability: float
    p: float

    @lru_cache(maxsize=512)
    def gain(self, cutoff: float) -> float:
        """Value of distinguishing two usable outcomes at a fixed cutoff."""
        p = self.p
        mean = p * self.changed + (1 - p) * self.stable
        value = self.availability * (
            p * max(self.changed - cutoff, 0.0)
            + (1 - p) * max(self.stable - cutoff, 0.0)
            - max(mean - cutoff, 0.0)
        )
        return value if value >= 1e-12 else 0.0


def _estimate(rows: list[Training]) -> Cell:
    n = len(rows)
    flips = [row for row in rows if row.flip is True]
    same = [row for row in rows if row.flip is False]
    usable = len(flips) + len(same)
    q = (sum(row.miss for row in rows) + 1) / (n + 2)
    changed = (sum(row.miss for row in flips) + 4*q) / (len(flips) + 4)
    stable = (sum(row.miss for row in same) + 4*q) / (len(same) + 4)
    availability = usable / n if n else 0.0
    p = len(flips) / usable if usable else 0.0
    risk = availability * (p*changed + (1-p)*stable) + (1-availability)*q
    return Cell(risk, changed, stable, availability, p)


def _slots(n: int, pct: int) -> int:
    if type(pct) is not int or not 0 <= pct <= 100:
        raise ValueError("Capacity must be an integer percentage from 0 to 100")
    return n * pct // 100


@dataclass(frozen=True)
class Fitted:
    cells: dict[tuple[int, bool], Cell]
    training_risks: tuple[float, ...]

    def cell(self, case: Visible) -> Cell:
        return self.cells[case.confidence, case.tie]

    def cutoff(self, review_pct: int) -> float:
        slots = max(1, _slots(len(self.training_risks), review_pct))
        return self.training_risks[slots-1] if self.training_risks else 0.5


def fit(training: Iterable[Training]) -> Fitted:
    groups = {(i, tie): [] for i in range(1, 6) for tie in (False, True)}
    for row in training:
        if type(row.miss) is not bool or (row.flip is not None and type(row.flip) is not bool):
            raise ValueError("Expected a boolean miss and a boolean or missing flip")
        groups[row.case.confidence, row.case.tie].append(row)
    cells = {key: _estimate(group) for key, group in groups.items()}
    # Weight a cell by its training frequency, including failed repeats.
    risks = [cells[key].risk for key, group in groups.items() for _ in group]
    return Fitted(cells, tuple(sorted(risks, reverse=True)))


def priorities(records: Iterable[str], seed: int) -> Ranks:
    """Smaller priorities go first. Subsets preserve the same tie order."""
    ids = tuple(records)
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate record in judge batch")

    def stream(stage):
        prefix = f"{stage}:{seed}:"
        return {r: int.from_bytes(sha256((prefix + r).encode()).digest(), "big") for r in ids}

    return stream("request"), stream("review")


def _batch(cases, method, review_pct):
    if method not in POLICIES:
        raise ValueError(f"Unknown policy {method!r}")
    cases = tuple(cases)
    if len({c.record for c in cases}) != len(cases):
        raise ValueError("Duplicate record in judge batch")
    if not _slots(len(cases), review_pct):
        raise ValueError("No review slots for this judge batch")
    return cases


def requests(cases: Iterable[Visible], model: Fitted, method: str,
             repeat_pct: int, review_pct: int, ranks: Ranks) -> tuple[str, ...]:
    """Allocate requests using only information visible before the repeat."""
    cases = _batch(cases, method, review_pct)
    limit = _slots(len(cases), repeat_pct)
    if method in ("none", "raw"):
        return ()
    if method == "all":
        return tuple(sorted(c.record for c in cases))
    cutoff = model.cutoff(review_pct)

    def key(c):
        if method == "learned":
            priority = -model.cell(c).gain(cutoff)
        elif method == "confidence":
            priority = c.confidence
        else:
            priority = 0
        return priority, ranks[0][c.record], c.record

    return tuple(c.record for c in sorted(cases, key=key)[:limit])


def reviews(cases: Iterable[Visible], model: Fitted, method: str, review_pct: int,
            ranks: Ranks, responses: Mapping[str, Optional[bool]]) -> tuple[str, ...]:
    """Responses contains only requests. Absence and failure both retain risk r."""
    cases = _batch(cases, method, review_pct)
    limit = _slots(len(cases), review_pct)

    def key(c):
        if method == "raw":
            priority = c.confidence
        else:
            cell = model.cell(c)
            flip = None if method == "none" else responses.get(c.record)
            if flip is not None and type(flip) is not bool:
                raise ValueError("Invalid repeat response")
            risk = cell.risk if flip is None else (cell.changed if flip else cell.stable)
            priority = -risk
        return priority, ranks[1][c.record], c.record

    return tuple(c.record for c in sorted(cases, key=key)[:limit])


def replay(cases: Iterable[Visible], model: Fitted, method: str, repeat_pct: int,
           review_pct: int, ranks: Ranks, lookup: Callable[[str], Optional[bool]]
           ) -> tuple[tuple[str, ...], tuple[str, ...], int]:
    cases = tuple(cases)
    requested = requests(cases, model, method, repeat_pct, review_pct, ranks)
    responses = {r: lookup(r) for r in requested}
    reviewed = reviews(cases, model, method, review_pct, ranks, responses)
    return requested, reviewed, sum(reply is None for reply in responses.values())
