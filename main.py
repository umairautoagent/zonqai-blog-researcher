"""ZonqAI Blog Researcher — Application Entry Point."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from src.core.config import SettingsManager
from src.core.constants import APP_NAME, APP_ORG, APP_VERSION
from src.core.logging_utils import get_logger, setup_logging
from src.storage.database import ResearchDatabase
from src.ui.main_window import MainWindow


def main() -> int:
    settings_manager = SettingsManager()
    setup_logging(settings_manager.settings.resolved_log_dir())
    logger = get_logger("main")
    logger.info("Launching %s v%s", APP_NAME, APP_VERSION)

    db = ResearchDatabase(settings_manager.settings.resolved_db_path())

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    app.setApplicationVersion(APP_VERSION)

    window = MainWindow(settings_manager, db)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
