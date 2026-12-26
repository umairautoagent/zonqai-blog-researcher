"""View 2: New Research configuration form (Automatic, Manual, or Both modes + full Section 4 options)."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.constants import (
    AI_PROVIDERS,
    ALL_SOURCE_IDS,
    CONTENT_TYPES,
    COUNTRIES,
    LANGUAGES,
    PREDEFINED_NICHES,
    PUBLISHING_FREQUENCIES,
    RESEARCH_PERIODS,
    SEARCH_INTENTS,
    SEO_DIFFICULTY_PREFERENCES,
)
from src.core.models import ResearchConfig


class NewResearchView(QWidget):
    """Full research configuration form supporting automatic, manual, and hybrid research."""

    launch_research_requested = Signal(object)  # ResearchConfig

    def __init__(self, default_config: ResearchConfig) -> None:
        super().__init__()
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
        title = QLabel("New Blog Research Configuration")
        title.setObjectName("SectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        self.btn_launch = QPushButton("Start 20-Blog Research")
        self.btn_launch.setObjectName("PrimaryButton")
        self.btn_launch.clicked.connect(self._emit_launch)
        hdr.addWidget(self.btn_launch)
        layout.addLayout(hdr)

        # Group 1: Website & Niche Identity
        g_site = QGroupBox("1. Website, Niche & Research Mode")
        f_site = QGridLayout(g_site)
        f_site.setSpacing(10)

        self.ed_session_name = QLineEdit()
        self.ed_session_name.setPlaceholderText("Optional custom session title (auto-generated if blank)")
        self.cb_mode = QComboBox()
        self.cb_mode.addItem("Both: Automatic Discovery + Manual Seed Topics (Recommended)", "both")
        self.cb_mode.addItem("Fully Automatic: Discover 20 Topics Automatically", "automatic")
        self.cb_mode.addItem("Manual: Research My Entered Topics / Keywords", "manual")

        self.ed_website_name = QLineEdit(default_config.website_name)
        self.ed_website_url = QLineEdit(default_config.website_url)

        self.cb_niche = QComboBox()
        self.cb_niche.addItems(PREDEFINED_NICHES)
        if default_config.niche in PREDEFINED_NICHES:
            self.cb_niche.setCurrentText(default_config.niche)

        self.ed_custom_niche = QLineEdit(default_config.custom_niche)
        self.ed_custom_niche.setPlaceholderText("Optional custom niche (overrides preset if filled)")

        self.ed_industry = QLineEdit(default_config.industry_category)
        self.ed_audience = QLineEdit(default_config.target_audience)

        f_site.addWidget(QLabel("Session Name:"), 0, 0)
        f_site.addWidget(self.ed_session_name, 0, 1)
        f_site.addWidget(QLabel("Research Mode:"), 0, 2)
        f_site.addWidget(self.cb_mode, 0, 3)

        f_site.addWidget(QLabel("Website / Blog Name:"), 1, 0)
        f_site.addWidget(self.ed_website_name, 1, 1)
        f_site.addWidget(QLabel("Website URL:"), 1, 2)
        f_site.addWidget(self.ed_website_url, 1, 3)

        f_site.addWidget(QLabel("Predefined Niche:"), 2, 0)
        f_site.addWidget(self.cb_niche, 2, 1)
        f_site.addWidget(QLabel("Custom Niche:"), 2, 2)
        f_site.addWidget(self.ed_custom_niche, 2, 3)

        f_site.addWidget(QLabel("Industry / Category:"), 3, 0)
        f_site.addWidget(self.ed_industry, 3, 1)
        f_site.addWidget(QLabel("Target Audience:"), 3, 2)
        f_site.addWidget(self.ed_audience, 3, 3)
        layout.addWidget(g_site)

        # Group 2: Geo, Intent, Volume & Cadence Settings
        g_scope = QGroupBox("2. Geographic Scope, Content Strategy & Targets")
        f_scope = QGridLayout(g_scope)
        f_scope.setSpacing(10)

        self.cb_country = QComboBox()
        self.cb_country.addItems(list(COUNTRIES.keys()))
        self.cb_country.setCurrentText(default_config.target_country)

        self.ed_region = QLineEdit(default_config.target_region)
        self.ed_region.setPlaceholderText("Optional city / state / region")

        self.cb_language = QComboBox()
        self.cb_language.addItems(list(LANGUAGES.keys()))
        self.cb_language.setCurrentText(default_config.language)

        self.cb_content_type = QComboBox()
        self.cb_content_type.addItems(CONTENT_TYPES)
        self.cb_content_type.setCurrentText(default_config.content_type)

        self.cb_period = QComboBox()
        self.cb_period.addItems(RESEARCH_PERIODS)
        self.cb_period.setCurrentText(default_config.research_period)

        self.sp_topic_count = QSpinBox()
        self.sp_topic_count.setRange(1, 50)
        self.sp_topic_count.setValue(default_config.topic_count)

        self.sp_min_words = QSpinBox()
        self.sp_min_words.setRange(300, 10000)
        self.sp_min_words.setSingleStep(100)
        self.sp_min_words.setValue(default_config.min_word_count)

        self.sp_max_words = QSpinBox()
        self.sp_max_words.setRange(500, 15000)
        self.sp_max_words.setSingleStep(100)
        self.sp_max_words.setValue(default_config.max_word_count)

        self.cb_difficulty = QComboBox()
        self.cb_difficulty.addItems(SEO_DIFFICULTY_PREFERENCES)
        self.cb_difficulty.setCurrentText(default_config.seo_difficulty_preference)

        self.cb_intent = QComboBox()
        self.cb_intent.addItems(SEARCH_INTENTS)
        self.cb_intent.setCurrentText(default_config.target_search_intent)

        self.cb_frequency = QComboBox()
        self.cb_frequency.addItems(PUBLISHING_FREQUENCIES)
        self.cb_frequency.setCurrentText(default_config.publishing_frequency)

        f_scope.addWidget(QLabel("Target Country:"), 0, 0)
        f_scope.addWidget(self.cb_country, 0, 1)
        f_scope.addWidget(QLabel("City / Region (Optional):"), 0, 2)
        f_scope.addWidget(self.ed_region, 0, 3)

        f_scope.addWidget(QLabel("Preferred Language:"), 1, 0)
        f_scope.addWidget(self.cb_language, 1, 1)
        f_scope.addWidget(QLabel("Content Type:"), 1, 2)
        f_scope.addWidget(self.cb_content_type, 1, 3)

        f_scope.addWidget(QLabel("Research Period:"), 2, 0)
        f_scope.addWidget(self.cb_period, 2, 1)
        f_scope.addWidget(QLabel("Number of Topics:"), 2, 2)
        f_scope.addWidget(self.sp_topic_count, 2, 3)

        f_scope.addWidget(QLabel("Min Word Count:"), 3, 0)
        f_scope.addWidget(self.sp_min_words, 3, 1)
        f_scope.addWidget(QLabel("Max Word Count:"), 3, 2)
        f_scope.addWidget(self.sp_max_words, 3, 3)

        f_scope.addWidget(QLabel("SEO Difficulty Pref:"), 4, 0)
        f_scope.addWidget(self.cb_difficulty, 4, 1)
        f_scope.addWidget(QLabel("Target Search Intent:"), 4, 2)
        f_scope.addWidget(self.cb_intent, 4, 3)

        f_scope.addWidget(QLabel("Publishing Frequency:"), 5, 0)
        f_scope.addWidget(self.cb_frequency, 5, 1)
        layout.addWidget(g_scope)

        # Group 3: Manual Seed Topics / Keywords
        g_manual = QGroupBox("3. Manual Topics / Seed Keywords (Optional in 'Both' mode, Required in 'Manual' mode)")
        m_lay = QVBoxLayout(g_manual)
        self.txt_manual = QTextEdit()
        self.txt_manual.setMaximumHeight(95)
        self.txt_manual.setPlaceholderText(
            "Enter one topic or keyword per line (e.g., AI agent workflows for small businesses, enterprise LLM governance)..."
        )
        m_lay.addWidget(self.txt_manual)
        layout.addWidget(g_manual)

        # Group 4: AI Provider Quick Override & Research Sources
        g_src = QGroupBox("4. AI Analysis Engine & Enabled Research Sources")
        src_lay = QVBoxLayout(g_src)

        ai_row = QHBoxLayout()
        self.cb_ai_provider = QComboBox()
        for pid, meta in AI_PROVIDERS.items():
            self.cb_ai_provider.addItem(str(meta["label"]), pid)
        self.cb_ai_model = QComboBox()
        self.cb_ai_model.setEditable(True)
        self.chk_use_ai = QCheckBox("Enable AI Synthesis (falls back to Non-AI Evidence Engine if no key is set)")
        self.chk_use_ai.setChecked(True)
        self.cb_ai_provider.currentIndexChanged.connect(self._sync_models)
        self._sync_models()

        ai_row.addWidget(QLabel("AI Provider:"))
        ai_row.addWidget(self.cb_ai_provider)
        ai_row.addWidget(QLabel("Model:"))
        ai_row.addWidget(self.cb_ai_model)
        ai_row.addWidget(self.chk_use_ai)
        src_lay.addLayout(ai_row)

        src_grid = QGridLayout()
        self.source_checks: dict[str, QCheckBox] = {}
        for idx, (sid, label) in enumerate(ALL_SOURCE_IDS):
            chk = QCheckBox(label)
            chk.setChecked(sid in default_config.enabled_sources)
            self.source_checks[sid] = chk
            src_grid.addWidget(chk, idx // 3, idx % 3)
        src_lay.addLayout(src_grid)
        layout.addWidget(g_src)

        layout.addStretch()
        scroll.setWidget(container)
        outer.addWidget(scroll)

    def _sync_models(self) -> None:
        pid = self.cb_ai_provider.currentData()
        models = AI_PROVIDERS.get(pid, {}).get("models", [])
        self.cb_ai_model.clear()
        self.cb_ai_model.addItems(list(models))

    def set_ai_defaults(self, provider: str, model: str, enabled: bool) -> None:
        idx = self.cb_ai_provider.findData(provider)
        if idx >= 0:
            self.cb_ai_provider.setCurrentIndex(idx)
        if model:
            self.cb_ai_model.setCurrentText(model)
        self.chk_use_ai.setChecked(enabled)

    def build_config(self) -> ResearchConfig:
        manual_lines = [
            line.strip()
            for line in self.txt_manual.toPlainText().splitlines()
            if line.strip()
        ]
        enabled = [sid for sid, chk in self.source_checks.items() if chk.isChecked()]
        min_w = self.sp_min_words.value()
        max_w = max(min_w + 200, self.sp_max_words.value())
        return ResearchConfig(
            session_name=self.ed_session_name.text().strip(),
            mode=str(self.cb_mode.currentData() or "both"),
            website_name=self.ed_website_name.text().strip() or "ZonqAI Blog",
            website_url=self.ed_website_url.text().strip() or "https://example.com",
            niche=self.cb_niche.currentText(),
            custom_niche=self.ed_custom_niche.text().strip(),
            target_country=self.cb_country.currentText(),
            target_region=self.ed_region.text().strip(),
            target_audience=self.ed_audience.text().strip() or "General audience",
            language=self.cb_language.currentText(),
            industry_category=self.ed_industry.text().strip() or self.cb_niche.currentText(),
            content_type=self.cb_content_type.currentText(),
            research_period=self.cb_period.currentText(),
            topic_count=self.sp_topic_count.value(),
            min_word_count=min_w,
            max_word_count=max_w,
            seo_difficulty_preference=self.cb_difficulty.currentText(),
            target_search_intent=self.cb_intent.currentText(),
            publishing_frequency=self.cb_frequency.currentText(),
            manual_topics=manual_lines,
            enabled_sources=enabled,
            ai_provider=str(self.cb_ai_provider.currentData() or "none"),
            ai_model=self.cb_ai_model.currentText().strip(),
            use_ai=self.chk_use_ai.isChecked(),
        )

    def _emit_launch(self) -> None:
        self.launch_research_requested.emit(self.build_config())
