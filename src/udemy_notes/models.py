"""Data models for course structure."""
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

class LectureStatus(Enum):
    PENDING = "pending"
    TRANSCRIPT_EXTRACTED = "transcript_extracted"
    NOTES_GENERATED = "notes_generated"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Resource:
    name: str
    url: str
    file_type: str  # pdf, zip, code, etc.
    downloaded: bool = False
    local_path: Optional[str] = None

@dataclass
class Lecture:
    id: str
    title: str
    url: str
    duration: Optional[str] = None
    transcript: Optional[str] = None
    notes: Optional[str] = None
    resources: list[Resource] = field(default_factory=list)
    status: LectureStatus = LectureStatus.PENDING

@dataclass
class Section:
    id: str
    title: str
    lectures: list[Lecture] = field(default_factory=list)

@dataclass
class Course:
    id: str
    title: str
    url: str
    instructor: str
    sections: list[Section] = field(default_factory=list)

    @property
    def total_lectures(self) -> int:
        return sum(len(s.lectures) for s in self.sections)

    @property
    def all_lectures(self) -> list[Lecture]:
        return [lec for sec in self.sections for lec in sec.lectures]
