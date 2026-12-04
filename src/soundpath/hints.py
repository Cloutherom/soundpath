"""Rule-based generator: scene graph -> short, prioritized audio hints (Russian).

The scene graph is what the recognition stage (detection + OCR) produces.
Each object has a type, a bearing (degrees, 0 = straight ahead, + = right),
a distance in metres and an optional state / text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

PRIORITY_ORDER = {"danger": 0, "navigation": 1, "info": 2}

HAZARD_TYPES = {"obstacle", "scooter", "open_hatch", "low_branch", "pole", "construction"}
NAVIGATION_TYPES = {"stop", "entrance", "crossing", "traffic_light", "stairs", "ramp"}
INFO_TYPES = {"notice", "sign"}

EARCONS = {"danger": "alert", "navigation": "tick", "info": "chime"}

TRAFFIC_LIGHT_STATES = {"red": "красный", "green": "зелёный", "yellow": "жёлтый", "off": "не работает"}


@dataclass
class SceneObject:
    id: str
    type: str
    bearing_deg: float = 0.0
    distance_m: float | None = None
    label: str | None = None
    state: str | None = None
    text: str | None = None
    routes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "SceneObject":
        return cls(
            id=str(d["id"]),
            type=d["type"],
            bearing_deg=float(d.get("bearing_deg", 0.0)),
            distance_m=d.get("distance_m"),
            label=d.get("label"),
            state=d.get("state"),
            text=d.get("text"),
            routes=[str(r) for r in d.get("routes", [])],
        )


@dataclass
class AudioHint:
    object_id: str
    priority: str
    category: str
    text: str
    clock: int | None
    distance_m: float | None
    earcon: str

    def to_dict(self) -> dict:
        return {
            "object_id": self.object_id,
            "priority": self.priority,
            "category": self.category,
            "text": self.text,
            "direction": None if self.clock is None else {"clock": self.clock},
            "distance_m": self.distance_m,
            "earcon": self.earcon,
        }


def bearing_to_clock(bearing_deg: float) -> int:
    """0° -> 12 o'clock, +30° -> 1 o'clock, -30° -> 11 o'clock."""
    hour = round((bearing_deg % 360) / 30) % 12
    return 12 if hour == 0 else hour


def _plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def where(obj: SceneObject) -> str:
    clock = bearing_to_clock(obj.bearing_deg)
    parts = [f"на {clock} {_plural(clock, 'час', 'часа', 'часов')}"]
    if obj.distance_m is not None:
        d = max(1, round(obj.distance_m))
        parts.append(f"{d} {_plural(d, 'метр', 'метра', 'метров')}")
    return ", ".join(parts)


def classify(obj: SceneObject) -> str:
    if obj.type in HAZARD_TYPES:
        return "danger"
    if obj.type in NAVIGATION_TYPES:
        return "navigation"
    return "info"


def phrase(obj: SceneObject) -> str:
    t = obj.type
    if t in HAZARD_TYPES:
        return f"Внимание: {obj.label or 'препятствие'}, {where(obj)}."
    if t == "stop":
        name = f" «{obj.label}»" if obj.label else ""
        routes = f", маршруты {', '.join(obj.routes)}" if obj.routes else ""
        return f"Остановка{name}, {where(obj)}{routes}."
    if t == "traffic_light":
        state = TRAFFIC_LIGHT_STATES.get(obj.state or "", obj.state or "сигнал неизвестен")
        return f"Светофор: {state}, {where(obj)}."
    if t == "crossing":
        kind = obj.label or "пешеходный переход"
        return f"{kind[0].upper()}{kind[1:]}, {where(obj)}."
    if t == "entrance":
        name = f": {obj.label}" if obj.label else ""
        door = f", {obj.state}" if obj.state else ""
        return f"Вход{name}, {where(obj)}{door}."
    if t in ("stairs", "ramp"):
        word = "Ступени" if t == "stairs" else "Пандус"
        return f"{word}, {where(obj)}."
    if t in INFO_TYPES and obj.text:
        return f"Объявление: «{obj.text}»."
    return f"{obj.label or t}, {where(obj)}."


def generate(objects: Iterable[SceneObject]) -> list[AudioHint]:
    """Danger first, then navigation by distance, then info."""
    hints = []
    for obj in objects:
        prio = classify(obj)
        hints.append(
            AudioHint(
                object_id=obj.id,
                priority=prio,
                category=obj.type,
                text=phrase(obj),
                clock=None if obj.type in INFO_TYPES else bearing_to_clock(obj.bearing_deg),
                distance_m=obj.distance_m,
                earcon=EARCONS[prio],
            )
        )
    far = float("inf")
    hints.sort(key=lambda h: (PRIORITY_ORDER[h.priority], h.distance_m if h.distance_m is not None else far))
    return hints


class HintSession:
    """Remembers what was already said; repeats an object only when it changed."""

    def __init__(self) -> None:
        self._said: dict[str, str] = {}

    def update(self, objects: Iterable[SceneObject]) -> list[AudioHint]:
        fresh = []
        for hint in generate(objects):
            if self._said.get(hint.object_id) != hint.text:
                self._said[hint.object_id] = hint.text
                fresh.append(hint)
        return fresh
