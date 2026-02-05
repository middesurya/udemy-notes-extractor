"""SQLite progress tracking for resumability."""
import json
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from .models import Course, Section, Lecture, LectureStatus

class ProgressDB:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS courses (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    url TEXT,
                    instructor TEXT,
                    data TEXT
                );
                CREATE TABLE IF NOT EXISTS lectures (
                    id TEXT PRIMARY KEY,
                    course_id TEXT,
                    status TEXT,
                    transcript TEXT,
                    notes TEXT,
                    FOREIGN KEY (course_id) REFERENCES courses(id)
                );
            """)

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def save_course(self, course: Course):
        """Save course structure."""
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO courses VALUES (?, ?, ?, ?, ?)",
                (course.id, course.title, course.url, course.instructor,
                 json.dumps(self._course_to_dict(course)))
            )
            for lecture in course.all_lectures:
                conn.execute(
                    "INSERT OR IGNORE INTO lectures VALUES (?, ?, ?, ?, ?)",
                    (lecture.id, course.id, lecture.status.value, None, None)
                )

    def load_course(self, course_id: str) -> Course | None:
        """Load course from database."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM courses WHERE id = ?", (course_id,)
            ).fetchone()
            if row:
                return self._dict_to_course(json.loads(row[0]))
        return None

    def update_lecture(self, lecture_id: str, status: LectureStatus,
                       transcript: str = None, notes: str = None):
        """Update lecture progress."""
        with self._connect() as conn:
            conn.execute("""
                UPDATE lectures SET status = ?, transcript = ?, notes = ?
                WHERE id = ?
            """, (status.value, transcript, notes, lecture_id))

    def get_lecture_status(self, lecture_id: str) -> tuple[LectureStatus, str, str]:
        """Get lecture status, transcript, and notes."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT status, transcript, notes FROM lectures WHERE id = ?",
                (lecture_id,)
            ).fetchone()
            if row:
                return LectureStatus(row[0]), row[1], row[2]
        return LectureStatus.PENDING, None, None

    def _course_to_dict(self, course: Course) -> dict:
        return {
            "id": course.id,
            "title": course.title,
            "url": course.url,
            "instructor": course.instructor,
            "sections": [
                {
                    "id": s.id,
                    "title": s.title,
                    "lectures": [
                        {"id": l.id, "title": l.title, "url": l.url}
                        for l in s.lectures
                    ]
                }
                for s in course.sections
            ]
        }

    def _dict_to_course(self, data: dict) -> Course:
        return Course(
            id=data["id"],
            title=data["title"],
            url=data["url"],
            instructor=data["instructor"],
            sections=[
                Section(
                    id=s["id"],
                    title=s["title"],
                    lectures=[
                        Lecture(id=l["id"], title=l["title"], url=l["url"])
                        for l in s["lectures"]
                    ]
                )
                for s in data["sections"]
            ]
        )
