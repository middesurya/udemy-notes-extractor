"""Compile course notes into markdown."""
from datetime import datetime
from pathlib import Path

from .models import Course, Section, Lecture

class MarkdownCompiler:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir

    def compile(self, course: Course) -> str:
        """Compile all notes into single markdown."""
        parts = [
            self._header(course),
            self._toc(course),
            self._sections(course),
            self._resources_index(course),
        ]
        return "\n\n".join(parts)

    def _header(self, course: Course) -> str:
        return f"""# {course.title}

**Instructor:** {course.instructor}
**Course URL:** [{course.url}]({course.url})
**Notes Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}
**Total Lectures:** {course.total_lectures}

---"""

    def _toc(self, course: Course) -> str:
        lines = ["## Table of Contents\n"]
        for sec_idx, section in enumerate(course.sections, 1):
            anchor = self._anchor(section.title)
            lines.append(f"### [{sec_idx}. {section.title}](#{anchor})\n")
            for lec_idx, lecture in enumerate(section.lectures, 1):
                lec_anchor = self._anchor(lecture.title)
                lines.append(f"- [{sec_idx}.{lec_idx} {lecture.title}](#{lec_anchor})")
        return "\n".join(lines)

    def _sections(self, course: Course) -> str:
        parts = []
        for sec_idx, section in enumerate(course.sections, 1):
            parts.append(f"## {sec_idx}. {section.title}")
            for lec_idx, lecture in enumerate(section.lectures, 1):
                parts.append(self._lecture(lecture, sec_idx, lec_idx))
        return "\n\n".join(parts)

    def _lecture(self, lecture: Lecture, sec_idx: int, lec_idx: int) -> str:
        lines = [f"### {sec_idx}.{lec_idx} {lecture.title}\n"]

        if lecture.notes:
            lines.append(lecture.notes)
        else:
            lines.append("*Notes not available for this lecture.*")

        if lecture.resources:
            lines.append("\n**Resources:**")
            for r in lecture.resources:
                if r.local_path:
                    lines.append(f"- [{r.name}]({r.local_path})")
                else:
                    lines.append(f"- {r.name} (download failed)")

        return "\n".join(lines)

    def _resources_index(self, course: Course) -> str:
        lines = ["---\n\n## Resources Index\n"]
        has_resources = False

        for section in course.sections:
            for lecture in section.lectures:
                if lecture.resources:
                    has_resources = True
                    lines.append(f"**{lecture.title}:**")
                    for r in lecture.resources:
                        status = "[x]" if r.downloaded else "[ ]"
                        lines.append(f"- {status} {r.name} ({r.file_type})")

        if not has_resources:
            lines.append("*No downloadable resources in this course.*")

        return "\n".join(lines)

    def _anchor(self, text: str) -> str:
        """Convert text to markdown anchor."""
        return text.lower().replace(' ', '-').replace('.', '').replace(',', '')

    def save(self, course: Course, content: str) -> Path:
        """Save markdown to file."""
        safe_title = "".join(c if c.isalnum() or c in ' -_' else '' for c in course.title)
        safe_title = safe_title.replace(' ', '_')[:50]

        course_dir = self.output_dir / safe_title
        course_dir.mkdir(parents=True, exist_ok=True)

        filepath = course_dir / f"{safe_title}_notes.md"
        filepath.write_text(content, encoding='utf-8')
        return filepath
