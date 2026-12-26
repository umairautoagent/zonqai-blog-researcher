"""View 10: AI Provider Settings, Secure OS Keyring API Keys, Compliance, Theme & Logs."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.ai.providers import build_ai_provider
from src.core.config import SettingsManager
from src.core.constants import AI_PROVIDERS, OPTIONAL_SEARCH_API_KEYS


class SettingsView(QWidget):
    """Manages AI providers, secure keyring credentials, compliance rules, theme, and logs."""

    settings_saved = Signal()
    theme_changed = Signal(str)

    def __init__(self, settings_manager: SettingsManager) -> None:
        super().__init__()
        self.sm = settings_manager

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        hdr = QHBoxLayout()
        title = QLabel("Settings, AI Providers & Secure Credentials")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()

        btn_test = QPushButton("Test AI Connection")
        btn_test.clicked.connect(self._test_ai)
        btn_save = QPushButton("Save Settings")
        btn_save.setObjectName("PrimaryButton")
        btn_save.clicked.connect(self._save)
        hdr.addWidget(btn_test)
        hdr.addWidget(btn_save)
        layout.addLayout(hdr)

        # Group 1: AI Provider Configuration
        g_ai = QGroupBox("1. AI Provider Integration (Secrets stored in OS Credential Manager)")
        f_ai = QFormLayout(g_ai)

        self.lbl_vault = QLabel(f"Secure Storage Backend: {self.sm.secrets.backend_description}")
        self.lbl_vault.setObjectName("KpiLabel")
        f_ai.addRow(self.lbl_vault)

        self.cb_provider = QComboBox()
        for pid, meta in AI_PROVIDERS.items():
            self.cb_provider.addItem(str(meta["label"]), pid)
        self.cb_model = QComboBox()
        self.cb_model.setEditable(True)
        self.cb_provider.currentIndexChanged.connect(self._sync_models)

        self.ed_ollama_url = QLineEdit(self.sm.settings.ai.ollama_base_url)
        self.chk_enable_ai = QCheckBox("Enable AI-powered synthesis (uncheck to run Non-AI Evidence mode)")
        self.chk_enable_ai.setChecked(self.sm.settings.ai.enable_ai_analysis)

        self.key_inputs: dict[str, QLineEdit] = {}
        for key_id, label in [
            ("gemini_api_key", "Google Gemini API Key:"),
            ("openai_api_key", "OpenAI API Key:"),
            ("openrouter_api_key", "OpenRouter API Key:"),
        ]:
            ed = QLineEdit()
            ed.setEchoMode(QLineEdit.Password)
            has_k = self.sm.secrets.has_secret(key_id)
            ed.setPlaceholderText("Saved securely in Credential Manager (leave blank to keep)" if has_k else "Enter API key (never written to config.json or logs)")
            self.key_inputs[key_id] = ed

        f_ai.addRow("Preferred AI Provider:", self.cb_provider)
        f_ai.addRow("Preferred Model:", self.cb_model)
        f_ai.addRow("Ollama Base URL:", self.ed_ollama_url)
        f_ai.addRow("", self.chk_enable_ai)
        for key_id, label in [
            ("gemini_api_key", "Google Gemini API Key:"),
            ("openai_api_key", "OpenAI API Key:"),
            ("openrouter_api_key", "OpenRouter API Key:"),
        ]:
            f_ai.addRow(label, self.key_inputs[key_id])
        layout.addWidget(g_ai)

        # Group 2: Optional Search / SERP API Keys
        g_search = QGroupBox("2. Optional Official Search & SERP API Keys (Enhances Live SERP / Trends / PAA)")
        f_search = QFormLayout(g_search)
        for key_id, desc in OPTIONAL_SEARCH_API_KEYS.items():
            ed = QLineEdit()
            ed.setEchoMode(QLineEdit.Password)
            has_k = self.sm.secrets.has_secret(key_id)
            ed.setPlaceholderText("Saved securely (leave blank to keep)" if has_k else "Optional")
            self.key_inputs[key_id] = ed
            f_search.addRow(desc + ":", ed)
        layout.addWidget(g_search)

        # Group 3: Compliance, Crawler & Storage
        g_comp = QGroupBox("3. Compliance, Storage & Interface Preferences")
        f_comp = QFormLayout(g_comp)

        self.chk_robots = QCheckBox("Strictly respect robots.txt when inspecting competitor web pages")
        self.chk_robots.setChecked(self.sm.settings.sources.respect_robots_txt)
        self.chk_playwright = QCheckBox("Enable Playwright headless browser fallback (for permitted public JS pages)")
        self.chk_playwright.setChecked(self.sm.settings.sources.use_playwright_fallback)

        self.sp_delay = QDoubleSpinBox()
        self.sp_delay.setRange(0.1, 5.0)
        self.sp_delay.setSingleStep(0.1)
        self.sp_delay.setValue(self.sm.settings.sources.request_delay_seconds)

        self.sp_retries = QSpinBox()
        self.sp_retries.setRange(0, 5)
        self.sp_retries.setValue(self.sm.settings.sources.max_retries)

        exp_row = QHBoxLayout()
        self.ed_export_dir = QLineEdit(str(self.sm.settings.resolved_export_dir()))
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_export_dir)
        exp_row.addWidget(self.ed_export_dir)
        exp_row.addWidget(btn_browse)

        self.cb_theme = QComboBox()
        self.cb_theme.addItems(["dark", "light"])
        self.cb_theme.setCurrentText(self.sm.settings.ui.theme)

        f_comp.addRow("", self.chk_robots)
        f_comp.addRow("", self.chk_playwright)
        f_comp.addRow("Per-Domain Rate Limit Delay (sec):", self.sp_delay)
        f_comp.addRow("Max Request Retries:", self.sp_retries)
        f_comp.addRow("Excel Export Folder:", exp_row)
        f_comp.addRow("UI Theme:", self.cb_theme)
        layout.addWidget(g_comp)

        # Group 4: Optional WordPress Draft-Only REST Integration
        g_wp = QGroupBox("4. Optional WordPress Draft-Only Integration (Never Auto-Publishes)")
        f_wp = QFormLayout(g_wp)
        self.ed_wp_url = QLineEdit(self.sm.settings.wordpress.site_url)
        self.ed_wp_url.setPlaceholderText("https://yourblog.com (optional)")
        self.ed_wp_user = QLineEdit(self.sm.settings.wordpress.username)
        self.ed_wp_user.setPlaceholderText("WordPress username")
        self.ed_wp_pass = QLineEdit()
        self.ed_wp_pass.setEchoMode(QLineEdit.Password)
        has_wp_pw = self.sm.secrets.has_secret("wordpress_app_password")
        self.ed_wp_pass.setPlaceholderText(
            "Saved securely in Credential Manager (leave blank to keep)"
            if has_wp_pw
            else "WordPress Application Password (stored in Credential Manager)"
        )
        self.key_inputs["wordpress_app_password"] = self.ed_wp_pass
        btn_test_wp = QPushButton("Test WordPress Draft-Only Connection")
        btn_test_wp.clicked.connect(self._test_wordpress)

        f_wp.addRow("WordPress Site URL:", self.ed_wp_url)
        f_wp.addRow("WordPress Username:", self.ed_wp_user)
        f_wp.addRow("Application Password:", self.ed_wp_pass)
        f_wp.addRow("", btn_test_wp)
        layout.addWidget(g_wp)

        # Group 5: Redacted Application Log Preview
        g_log = QGroupBox("5. Application Log Tail (API Keys Automatically Redacted)")
        l_lay = QVBoxLayout(g_log)
        btn_refresh_log = QPushButton("Refresh Log View")
        btn_refresh_log.clicked.connect(self.refresh_log_view)
        self.log_viewer = QPlainTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setMaximumHeight(160)
        l_lay.addWidget(btn_refresh_log)
        l_lay.addWidget(self.log_viewer)
        layout.addWidget(g_log)

        layout.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)

        # Populate current provider/model
        idx = self.cb_provider.findData(self.sm.settings.ai.provider)
        if idx >= 0:
            self.cb_provider.setCurrentIndex(idx)
        self._sync_models()
        self.cb_model.setCurrentText(self.sm.settings.ai.model)
        self.refresh_log_view()

    def _sync_models(self) -> None:
        pid = self.cb_provider.currentData()
        models = AI_PROVIDERS.get(pid, {}).get("models", [])
        self.cb_model.clear()
        self.cb_model.addItems(list(models))

    def _browse_export_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Select Excel Export Folder", self.ed_export_dir.text())
        if chosen:
            self.ed_export_dir.setText(chosen)

    def _save(self) -> None:
        s = self.sm.settings
        s.ai.provider = str(self.cb_provider.currentData() or "none")
        s.ai.model = self.cb_model.currentText().strip()
        s.ai.ollama_base_url = self.ed_ollama_url.text().strip() or "http://localhost:11434"
        s.ai.enable_ai_analysis = self.chk_enable_ai.isChecked()

        s.sources.respect_robots_txt = self.chk_robots.isChecked()
        s.sources.use_playwright_fallback = self.chk_playwright.isChecked()
        s.sources.request_delay_seconds = self.sp_delay.value()
        s.sources.max_retries = self.sp_retries.value()
        s.storage.export_dir = self.ed_export_dir.text().strip()
        s.ui.theme = self.cb_theme.currentText()
        s.wordpress.site_url = self.ed_wp_url.text().strip()
        s.wordpress.username = self.ed_wp_user.text().strip()
        self.sm.save(s)

        for key_id, ed in self.key_inputs.items():
            val = ed.text().strip()
            if val:
                self.sm.secrets.set_secret(key_id, val)
                ed.clear()
                ed.setPlaceholderText("Saved securely in Credential Manager (leave blank to keep)")

        self.theme_changed.emit(s.ui.theme)
        self.settings_saved.emit()
        QMessageBox.information(self, "Settings Saved", "Settings and secure credentials have been saved.")

    def _test_wordpress(self) -> None:
        from src.export.wordpress_rest import WordPressDraftClient

        pw = self.ed_wp_pass.text().strip() or self.sm.secrets.get_secret("wordpress_app_password")
        client = WordPressDraftClient(
            site_url=self.ed_wp_url.text().strip(),
            username=self.ed_wp_user.text().strip(),
            app_password=pw,
        )
        ok, msg = client.test_connection()
        if ok:
            QMessageBox.information(self, "WordPress Connected (Draft-Only)", msg)
        else:
            QMessageBox.warning(self, "WordPress Connection Check", msg)

    def _test_ai(self) -> None:
        # Temporarily store entered key if user typed one before clicking Save
        pid = str(self.cb_provider.currentData() or "none")
        key_name = str(AI_PROVIDERS.get(pid, {}).get("key_name", ""))
        if key_name and key_name in self.key_inputs and self.key_inputs[key_name].text().strip():
            self.sm.secrets.set_secret(key_name, self.key_inputs[key_name].text().strip())

        provider = build_ai_provider(
            self.sm,
            provider_override=pid,
            model_override=self.cb_model.currentText().strip(),
            use_ai=self.chk_enable_ai.isChecked(),
        )
        ok, msg = provider.test_connection()
        if ok:
            QMessageBox.information(self, "AI Connection Verified", msg)
        else:
            QMessageBox.warning(self, "AI Connection Check", msg)

    def refresh_log_view(self) -> None:
        log_file: Path = self.sm.settings.resolved_log_dir() / "zonqai_researcher.log"
        if log_file.exists():
            lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-80:]
            self.log_viewer.setPlainText("\n".join(lines))
        else:
            self.log_viewer.setPlainText("Log file will appear after activity is recorded.")
