"""Objects that report where they are, and questions about zones at a later moment.

A report holds a time t, a place (x, y), a velocity (vx, vy) and the error of the place. After s seconds the object can be anywhere in a box around x + vx s, y + vy s, whose half side is
    r(s) = error + growth s + acceleration m (2 s - m) / 2      with m = min(s, until)
growth is the error of the velocity, acceleration the largest change of speed, until the time after which the speed has changed as far as it can. A zone is (x1, y1, x2, y2). An object is
certainly inside if its whole box lies in the zone, and possibly inside if its box touches the zone. Lengths and times in any units that fit together, for example metres and seconds."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from . import boxes

HERE = os.path.dirname(os.path.abspath(__file__))
METHODS = {"core, weighted": dict(kind="core", path=0, group=0.2), "core": dict(kind="core", path=0), "rectangle": dict(kind="outer", path=0), "rectangle, best path": dict(kind="outer", path=1),
           "shortest side": dict(kind="side", path=0), "shortest side, weighted": dict(kind="side", path=0, group=0.2), "corner points": dict(kind="corner", path=0), "corner points, best path": dict(kind="corner", path=1),
           "core and side, weighted": dict(kind="inner", path=0, group=0.2),
           "core above leaves only": dict(kind="core1", path=0, group=0.2), "centres and radii": dict(kind="radius", path=0, group=0.2), "time buckets": dict(kind="buckets"), "scan": dict(kind="scan")}
"""core, weighted: the index of the manuscript, whose entries hold a bound from the inside beside the enclosing rectangle. rectangle: entries of the TPR-tree; best path: the insertion of the
TPR*-tree; shortest side: the rule of the U-tree carried over to moving boxes; corner points: the same entries as core, in a TPR-tree that takes the lower and the upper side of a box on both
axes for one moving point in four dimensions; time buckets: in the style of the Bx-tree; scan: every object. All of them give the same answers."""


@dataclass(frozen=True)
class Answer:
    certain: np.ndarray        # numbers of the objects that are inside, whatever happened since their reports
    possible: np.ndarray       # numbers of the objects that may be inside (the certain ones among them)
    pages: tuple               # pages of 4,096 bytes that were opened for the two lists


class Fleet:
    """Fleet(horizon=60, zone=1000): the index is arranged for questions up to horizon seconds ahead and for zones with sides of about this length. A good horizon is a sixteenth of the
    usual time between two reports. method: a key of METHODS."""

    def __init__(self, *, horizon: float = 60.0, zone: float = 1000.0, method: str = "core, weighted", slot: float = 60.0, cell: float = 2000.0, speeds: Sequence[float] = (0.26, 3.0)):
        if method not in METHODS:
            raise ValueError(f"method must be one of {', '.join(METHODS)}")
        if not (horizon >= 0 and zone > 0):
            raise ValueError("horizon must not be negative and zone must be positive")
        k = dict(METHODS[method])
        if k["kind"] == "buckets":                                       # length of a time slot, side of a grid cell, limits of the speed classes
            k.update(dt=slot, cell=cell, edges=speeds)
        elif k["kind"] != "scan":
            k.update(H=float(horizon), Q=float(zone))
        self.method, self._index, self._now = method, boxes.Index(**k), -np.inf

    def report(self, ids, t, x, y, vx=0.0, vy=0.0, *, error, growth=0.0, acceleration=0.0, until=0.0, now=None) -> None:
        """new reports of some objects; one number stands for all of them. An older report of the same object is replaced. now: the moment at which they are written, the latest t if left out"""
        ids = np.atleast_1d(np.asarray(ids))
        rows = np.empty((len(ids), 9), np.float64)
        for j, v in enumerate((t, x, y, vx, vy, error, growth, acceleration, until)):
            rows[:, j] = v
        self.update(ids, rows, now)

    def update(self, ids, rows, now=None) -> None:
        """the same with one row per object: t, x, y, vx, vy, error, growth, acceleration, until (kept as floats of 32 bits, so take t from a near moment and x, y from a near place)"""
        ids, rows = np.atleast_1d(np.asarray(ids)), np.asarray(rows, np.float64)
        if rows.shape != (len(ids), 9) or not np.isfinite(rows).all() or (rows[:, 5:] < 0).any():
            raise ValueError("one row of nine finite numbers per object, please; the last four must not be negative")
        if len(ids) and (ids.min() < 0 or ids.max() >= 2 ** 32 - 1 or len(np.unique(ids)) < len(ids)):
            raise ValueError("ids must be different whole numbers from 0 to 4,294,967,294")
        if len(ids) == 0:
            return
        now = float(rows[:, 0].max() if now is None else now)
        if now < self._now or now < rows[:, 0].max():
            raise ValueError("time runs forward: now must not lie before an earlier update or before a report")
        self._now = now
        self._index.update(ids.astype(np.uint32), rows.astype(np.float32), now)

    def remove(self, ids, now=None) -> None:
        """objects that are no longer followed"""
        self._index.remove(np.atleast_1d(np.asarray(ids)).astype(np.uint32), self._now if now is None else float(now))

    def ask(self, zone: Sequence[float], t: float) -> Answer:
        """both lists for one zone (x1, y1, x2, y2) at a moment t that does not lie before the last update"""
        z = np.asarray(zone, float)
        if z.shape != (4,) or not (z[0] <= z[2] and z[1] <= z[3]):
            raise ValueError("a zone is x1, y1, x2, y2 with x1 <= x2 and y1 <= y2")
        if t < self._now:
            raise ValueError("the question lies before the last update")
        lists = [np.sort(self._index.ids(k, z, t, max(1, len(self)))).astype(np.int64) for k in ("certain", "possible")]
        return Answer(*lists, tuple(int(self._index.pages(k, z[None], t)[0]) for k in ("certain", "possible")))

    def pages(self, zones, t) -> dict[str, np.ndarray]:
        """pages opened for each of many zones (n rows), for both lists"""
        return {k: self._index.pages(k, np.asarray(zones, float), t) for k in ("certain", "possible")}

    def __len__(self) -> int:
        return int(self._index.stats()["objects"])


def gulf() -> tuple[np.ndarray, np.ndarray]:
    """1,600 invented ships in an invented gulf: their numbers and their last reports up to noon (7,200 s), one report every 30 minutes; metres and seconds"""
    r = np.fromfile(os.path.join(HERE, "data", "gulf.bin"), "<f4").reshape(-1, 9)
    return np.arange(len(r)), r
