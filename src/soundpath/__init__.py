"""SoundPath: structured audio hints for urban navigation."""

from .hints import AudioHint, HintSession, SceneObject, bearing_to_clock, generate

__all__ = ["AudioHint", "HintSession", "SceneObject", "bearing_to_clock", "generate"]
__version__ = "0.1.0"
