"""Background QThread worker for running the resumable research pipeline without freezing the GUI."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from src.core.models import BlogResearchRecord, ResearchSession
from src.engine.pipeline import ResearchPipeline


class ResearchWorker(QThread):
    """Runs ResearchPipeline off the main UI thread with pause, resume, and cancel controls."""

    progress_updated = Signal(int, str, str)  # percent, stage, message
    blog_completed = Signal(object)           # BlogResearchRecord
    session_finished = Signal(object)         # ResearchSession
    error_occurred = Signal(str)

    def __init__(self, pipeline: ResearchPipeline, session: ResearchSession) -> None:
        super().__init__()
        self.pipeline = pipeline
        self.session = session

    def run(self) -> None:
        try:
            updated = self.pipeline.run(
                self.session,
                on_progress=lambda pct, stg, msg: self.progress_updated.emit(pct, stg, msg),
                on_blog_completed=lambda blog: self.blog_completed.emit(blog),
            )
            self.session_finished.emit(updated)
        except Exception as exc:
            self.error_occurred.emit(str(exc))

    def pause(self) -> None:
        self.pipeline.pause()

    def resume(self) -> None:
        self.pipeline.resume()

    def cancel(self) -> None:
        self.pipeline.cancel()
