"""Session scoped storage contract; no audio or transcript persistence."""
from typing import Protocol
from pipeline.schemas import SpeechProfile, Comparison

class ProfileStore(Protocol):
    def save(self, profile: SpeechProfile, comparison: Comparison | None = None) -> None: ...
    def profiles(self) -> list[SpeechProfile]: ...

class SessionStore:
    def __init__(self): self._profiles: list[SpeechProfile]=[]
    def save(self, profile: SpeechProfile, comparison: Comparison | None=None) -> None:
        if all(p.recording_id != profile.recording_id for p in self._profiles): self._profiles.append(profile)
    def profiles(self) -> list[SpeechProfile]: return list(self._profiles)
