import json
import os
import shutil
import sys
from PIL import Image, ImageChops, ImageOps
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QColorDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtGui import QColor, QDragEnterEvent, QDropEvent, QFont, QImage, QPixmap
from processor import ImageProcessor
from utils import (
    build_watermark_groups,
    DEFAULT_EXIF_FIELDS,
    DEFAULT_SELECTED_EXIF_FIELDS,
    DEFAULT_EXIF_FONT,
    DEFAULT_SIGNATURE_FONT,
    EXIF_FIELD_LABELS,
    FONT_PRESETS,
    get_exif_data,
    get_contrasting_text_color,
    recommend_zhongguose_candidates,
    recommend_zhongguose_palette,
    rgb_luminance,
    sanitize_exif_text,
    STYLE_PRESETS,
)


WINDOW_STYLESHEET = """
QMainWindow {
    background: #EEF2F7;
}
QWidget#appRoot, QWidget#settingsContent, QWidget#settingsViewport, QFrame#settingsHeader {
    background: transparent;
}
QLabel#heroTitle {
    color: #111827;
    font-size: 22px;
    font-weight: 700;
}
QLabel#heroSubtitle {
    color: #6B7280;
    font-size: 13px;
}
QLabel#sectionTitle {
    color: #111827;
    font-size: 15px;
    font-weight: 600;
}
QLabel#sectionSubtitle {
    color: #6B7280;
    font-size: 12px;
}
QLabel#hintText {
    color: #9CA3AF;
    font-size: 12px;
}
QFrame#surfacePanel {
    background: #F8FAFC;
    border: 1px solid #D9E2EC;
    border-radius: 22px;
}
QFrame#previewCard, QFrame#panelCard {
    background: white;
    border: 1px solid #E5E7EB;
    border-radius: 18px;
}
QFrame#actionCard {
    background: white;
    border: 1px solid #E5E7EB;
    border-radius: 16px;
}
QLabel#previewHint {
    color: #64748B;
    font-size: 14px;
}
QPushButton {
    min-height: 42px;
    border-radius: 12px;
    border: 1px solid #D0D7E2;
    background: #F8FAFC;
    color: #0F172A;
    font-size: 13px;
    font-weight: 600;
    padding: 0 16px;
}
QPushButton:hover {
    background: #EFF6FF;
    border-color: #93C5FD;
}
QPushButton:disabled {
    color: #94A3B8;
    background: #F8FAFC;
    border-color: #E2E8F0;
}
QPushButton#primaryButton {
    background: #2563EB;
    color: white;
    border: none;
}
QPushButton#primaryButton:hover {
    background: #1D4ED8;
}
QPushButton#compactToggle {
    min-height: 28px;
    max-height: 28px;
    min-width: 74px;
    padding: 0 10px;
    border-radius: 10px;
    font-size: 12px;
    background: #F1F5F9;
    border: 1px solid #D8E1EB;
    color: #334155;
}
QPushButton#compactToggle:hover {
    background: #E2E8F0;
    border-color: #B6C2D2;
}
QPushButton#colorButton {
    min-height: 28px;
    max-height: 28px;
    min-width: 28px;
    max-width: 28px;
    border-radius: 14px;
    padding: 0;
}
QPushButton#paletteSwatch {
    min-height: 28px;
    max-height: 28px;
    min-width: 28px;
    max-width: 28px;
    border-radius: 14px;
    padding: 0;
}
QComboBox, QLineEdit {
    min-height: 42px;
    border-radius: 12px;
    border: 1px solid #D0D7E2;
    background: #F8FAFC;
    padding: 0 14px;
    color: #111827;
    font-size: 13px;
}
QLineEdit::placeholder {
    color: #94A3B8;
}
QComboBox:hover, QLineEdit:hover,
QComboBox:focus, QLineEdit:focus {
    border-color: #60A5FA;
    background: white;
}
QComboBox QAbstractItemView {
    border: 1px solid #D0D7E2;
    background: white;
    color: #111827;
    selection-background-color: #DBEAFE;
    selection-color: #111827;
    outline: none;
}
QCheckBox {
    spacing: 8px;
    color: #1F2937;
    font-size: 13px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
}
QCheckBox::indicator:unchecked {
    border: 1px solid #94A3B8;
    border-radius: 5px;
    background: white;
}
QCheckBox::indicator:checked {
    border: 1px solid #2563EB;
    border-radius: 5px;
    background: #2563EB;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 0 4px 0;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 5px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
    height: 0;
}
QStatusBar {
    background: #EEF2F7;
    color: #475569;
}
QSplitter::handle {
    background: transparent;
    width: 10px;
}
"""

DARK_WINDOW_STYLESHEET = """
QMainWindow { background: #0B1220; }
QWidget#appRoot { background: #0B1220; }
QWidget#settingsViewport, QWidget#settingsContent, QFrame#settingsHeader { background: #0B1220; }
QLabel#heroTitle { color: #F8FAFC; font-size: 22px; font-weight: 700; }
QLabel#heroSubtitle { color: #9FB0C8; font-size: 12px; }
QLabel#sectionSubtitle { color: #8FA1BC; font-size: 12px; }
QLabel#sectionTitle { color: #F8FAFC; font-size: 15px; font-weight: 600; }
QLabel#hintText, QLabel#previewHint { color: #7F93B0; font-size: 12px; }
QFrame#surfacePanel { background: #0F172A; border: 1px solid #172338; border-radius: 22px; }
QFrame#previewCard, QFrame#panelCard, QFrame#actionCard { background: #101A2D; border: 1px solid #1D2A40; border-radius: 18px; }
QPushButton { min-height: 42px; border-radius: 12px; border: 1px solid #2A3B57; background: #162235; color: #EAF2FF; font-size: 13px; font-weight: 600; padding: 0 16px; }
QPushButton:hover { background: #1A2A41; border-color: #60A5FA; }
QPushButton:disabled { color: #6B7D99; background: #111A2A; border-color: #223146; }
QPushButton#primaryButton { background: #3B82F6; color: white; border: none; }
QPushButton#primaryButton:hover { background: #2563EB; }
QPushButton#compactToggle { min-height: 28px; max-height: 28px; min-width: 74px; padding: 0 10px; border-radius: 10px; font-size: 12px; background: #162235; border: 1px solid #2A3B57; color: #D7E3F4; }
QPushButton#compactToggle:hover { background: #1A2A41; border-color: #60A5FA; }
QPushButton#colorButton { min-height: 28px; max-height: 28px; min-width: 28px; max-width: 28px; border-radius: 14px; padding: 0; }
QPushButton#paletteSwatch { min-height: 28px; max-height: 28px; min-width: 28px; max-width: 28px; border-radius: 14px; padding: 0; }
QComboBox, QLineEdit { min-height: 42px; border-radius: 12px; border: 1px solid #2A3B57; background: #0E1728; padding: 0 14px; color: #F8FAFC; font-size: 13px; selection-background-color: #2563EB; }
QLineEdit::placeholder { color: #5F738F; }
QComboBox:hover, QLineEdit:hover, QComboBox:focus, QLineEdit:focus { border-color: #60A5FA; background: #122038; }
QComboBox QAbstractItemView { border: 1px solid #22324A; background: #0E1728; color: #F8FAFC; selection-background-color: #1D4ED8; selection-color: #F8FAFC; outline: none; }
QCheckBox { spacing: 8px; color: #D7E3F4; font-size: 13px; }
QCheckBox::indicator { width: 18px; height: 18px; }
QCheckBox::indicator:unchecked { border: 1px solid #64748B; border-radius: 5px; background: #0E1728; }
QCheckBox::indicator:checked { border: 1px solid #3B82F6; border-radius: 5px; background: #3B82F6; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 0 4px 0; }
QScrollBar::handle:vertical { background: #334155; border-radius: 5px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #475569; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; height: 0; }
QStatusBar { background: #0B1220; color: #8FA1BC; border-top: 1px solid #172338; }
QSplitter::handle { background: transparent; width: 10px; }
QSlider::groove:horizontal { height: 6px; background: #334155; border-radius: 3px; }
QSlider::handle:horizontal { background: #60A5FA; width: 16px; margin: -5px 0; border-radius: 8px; }
"""

FILTER_OPTIONS = [
    ("原图 (Original)", "original"),
    ("暖色胶片 (Warm)", "warm"),
    ("冷色胶片 (Cool)", "cool"),
    ("黑白 (B&W)", "bw"),
    ("褪色 (Fade)", "fade"),
]

BORDER_OPTIONS = [
    ("极简边框 (Simple)", "simple"),
    ("宝丽来 (Polaroid)", "polaroid"),
    ("胶卷底片 (Film)", "film"),
    ("虚化填充 (Blur Fill)", "blurfill"),
]

MANUAL_EXIF_PLACEHOLDERS = {
    "Model": "例如：NIKON Z 9",
    "Lens": "例如：NIKKOR Z 600mm f/4 TC VR",
    "FocalLength": "例如：600mm",
    "Aperture": "例如：f/4.0",
    "Shutter": "例如：1/125s",
    "ISO": "例如：ISO 100",
    "Date": "例如：2000.01.01",
}

APP_DIR = os.path.dirname(os.path.abspath(__file__))
APP_DATA_DIR = os.path.join(APP_DIR, "user_data")
SIGNATURE_LIBRARY_DIR = os.path.join(APP_DATA_DIR, "signatures")
APP_STATE_PATH = os.path.join(APP_DATA_DIR, "app_state.json")
CUSTOM_STYLE_PRESETS_PATH = os.path.join(APP_DATA_DIR, "custom_style_presets.json")
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


class ModernButton(QPushButton):
    def __init__(self, text, primary=False):
        super().__init__(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        if primary:
            self.setObjectName("primaryButton")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Camera Watermark Studio")
        self.resize(1360, 860)
        self.setMinimumSize(1080, 720)
        self.setStyleSheet(WINDOW_STYLESHEET)
        self.setAcceptDrops(True)

        self.processor = ImageProcessor()
        self.current_image_path = None
        self.processed_pil_image = None
        self.current_border_color = (255, 255, 255)
        self.current_border_opacity = 100
        self.current_text_color = (15, 23, 42)
        self.default_dark_text_color = (15, 23, 42)
        self.default_film_text_color = (255, 255, 255)
        self.current_auto_text_color = self.default_dark_text_color
        self.text_color_overridden = False
        self.current_theme = "light"
        self.custom_style_presets = {}
        self.current_auto_palette_candidates = []
        self.exif_checkboxes = {}
        self.manual_exif_inputs = {}
        self.signature_image_path = ""
        self.current_exif_data = {}
        self.preview_drag_active = False
        self.preview_drag_start_pos = None
        self.preview_drag_start_offsets = (0, 0)
        self.drag_preview_plan = None
        self.preview_debounce_timer = QTimer(self)
        self.preview_debounce_timer.setSingleShot(True)
        self.preview_debounce_timer.setInterval(500)
        self.preview_debounce_timer.timeout.connect(self.update_preview)

        self._ensure_app_storage()
        self._build_ui()
        self._load_custom_style_presets()
        self._load_persisted_state()
        self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
        self._update_color_button(self.btn_text_color, self.current_text_color)
        self._update_signature_image_hint()
        self._toggle_exif_fields()
        self._update_style_specific_controls()
        self._apply_theme("light")
        self.statusBar().showMessage("打开或拖入照片后即可实时预览不同水印布局", 4000)

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("appRoot")
        self.setCentralWidget(root)

        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(18, 18, 18, 18)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        root_layout.addWidget(splitter)

        splitter.addWidget(self._build_preview_panel())
        splitter.addWidget(self._build_settings_panel())
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([920, 440])

    def _build_preview_panel(self):
        panel = QFrame()
        panel.setObjectName("surfacePanel")
        panel.setMinimumWidth(520)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        hero = QFrame()
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(0, 0, 0, 0)
        hero_layout.setSpacing(4)

        title = QLabel("Watermark Studio")
        title.setObjectName("heroTitle")
        subtitle = QLabel("更灵活的 EXIF 水印排版，适配横图、竖图和不同窗口比例。")
        subtitle.setObjectName("heroSubtitle")
        subtitle.setWordWrap(True)
        hero_layout.addWidget(title)
        hero_layout.addWidget(subtitle)
        layout.addWidget(hero)

        preview_card = QFrame()
        preview_card.setObjectName("previewCard")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(20, 20, 20, 16)
        preview_layout.setSpacing(14)

        self.image_label = QLabel("请打开或拖入一张照片开始预览")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setObjectName("previewHint")
        self.image_label.setWordWrap(True)
        self.image_label.setMinimumSize(420, 360)
        self.image_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.image_label.setMouseTracking(True)
        self.image_label.installEventFilter(self)

        self.drag_feedback_box = QFrame(self.image_label)
        self.drag_feedback_box.setStyleSheet("background: transparent; border: none;")
        self.drag_feedback_box.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.drag_feedback_label = QLabel(self.drag_feedback_box)
        self.drag_feedback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drag_feedback_label.setWordWrap(True)
        self.drag_feedback_label.setStyleSheet("background: transparent; border: none;")
        self.drag_feedback_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.drag_feedback_box.hide()

        self.preview_note = QLabel("预览区支持直接拖入图片，也支持拖动预览图调整水印位置，松手后会立即刷新。")
        self.preview_note.setObjectName("hintText")
        self.preview_note.setWordWrap(True)

        preview_layout.addWidget(self.image_label, 1)
        preview_layout.addWidget(self.preview_note)
        layout.addWidget(preview_card, 1)

        action_card = QFrame()
        action_card.setObjectName("actionCard")
        action_layout = QHBoxLayout(action_card)
        action_layout.setContentsMargins(18, 14, 18, 14)
        action_layout.setSpacing(12)

        action_hint = QLabel("支持 JPG / JPEG / PNG / WEBP")
        action_hint.setObjectName("hintText")

        self.btn_open = ModernButton("打开照片")
        self.btn_open.clicked.connect(self.open_image)

        self.btn_save = ModernButton("导出水印图", primary=True)
        self.btn_save.clicked.connect(self.save_image)
        self.btn_save.setEnabled(False)

        self.btn_batch = ModernButton("批量导出")
        self.btn_batch.clicked.connect(self.batch_export)

        action_layout.addWidget(action_hint)
        action_layout.addStretch()
        action_layout.addWidget(self.btn_open)
        action_layout.addWidget(self.btn_batch)
        action_layout.addWidget(self.btn_save)
        layout.addWidget(action_card)

        return panel

    def _build_settings_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(360)

        content = QWidget()
        content.setObjectName("settingsContent")
        scroll.setWidget(content)
        scroll.viewport().setObjectName("settingsViewport")

        layout = QVBoxLayout(content)
        layout.setContentsMargins(6, 0, 6, 0)
        layout.setSpacing(16)

        header = QFrame()
        header.setObjectName("settingsHeader")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(6, 6, 6, 0)
        header_layout.setSpacing(4)

        title = QLabel("设置")
        title.setObjectName("heroTitle")
        subtitle = QLabel("按需选择要显示的 EXIF 字段，并实时查看不同边框样式的排版效果。")
        subtitle.setObjectName("heroSubtitle")
        subtitle.setWordWrap(True)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        layout.addWidget(header)

        filter_card, filter_body, _, _ = self._create_panel_card(
            "风格",
            "先选画面氛围，再决定边框和水印内容。",
        )
        self.combo_filter = QComboBox()
        for label, value in FILTER_OPTIONS:
            self.combo_filter.addItem(label, value)
        self.combo_filter.currentIndexChanged.connect(self.update_preview)
        filter_body.addWidget(self._build_inline_field("滤镜", self.combo_filter))
        layout.addWidget(filter_card)

        border_card, border_body, _, _ = self._create_panel_card(
            "边框样式",
            "新的版式会根据水印内容自动增加留白，避免被裁切。",
        )
        self.combo_border = QComboBox()
        for label, value in BORDER_OPTIONS:
            self.combo_border.addItem(label, value)
        self.combo_border.currentIndexChanged.connect(self._handle_border_style_change)
        border_body.addWidget(self.combo_border)
        self.border_advanced_body, self.border_advanced_toggle = self._create_inline_collapsible_section(
            border_body,
            "边框调整",
            expanded=False,
        )
        self.border_advanced_body.addLayout(self._build_labeled_color_row("边框颜色", "btn_color", self.choose_color))
        self.slider_border_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_border_opacity.setRange(0, 100)
        self.slider_border_opacity.setValue(100)
        self.slider_border_opacity.valueChanged.connect(self._handle_border_opacity_changed)
        self.slider_border_opacity.sliderReleased.connect(self.update_preview)
        self.border_advanced_body.addWidget(self._build_inline_field("边框透明度", self.slider_border_opacity))
        self.slider_border_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_border_scale.setRange(50, 200)
        self.slider_border_scale.setValue(100)
        self.slider_border_scale.sliderReleased.connect(self.update_preview)
        self.border_advanced_body.addWidget(self._build_inline_field("边框大小", self.slider_border_scale))
        self.slider_border_ratio = QSlider(Qt.Orientation.Horizontal)
        self.slider_border_ratio.setRange(50, 200)
        self.slider_border_ratio.setValue(100)
        self.slider_border_ratio.sliderReleased.connect(self.update_preview)
        self.border_advanced_body.addWidget(self._build_inline_field("边框比例", self.slider_border_ratio))
        self.slider_text_gap = QSlider(Qt.Orientation.Horizontal)
        self.slider_text_gap.setRange(50, 200)
        self.slider_text_gap.setValue(100)
        self.slider_text_gap.sliderReleased.connect(self.update_preview)
        self.border_advanced_body.addWidget(self._build_inline_field("图文间距", self.slider_text_gap))
        self.slider_blurfill_radius = QSlider(Qt.Orientation.Horizontal)
        self.slider_blurfill_radius.setRange(0, 48)
        self.slider_blurfill_radius.setValue(18)
        self.slider_blurfill_radius.sliderReleased.connect(self.update_preview)
        self.blurfill_radius_field = self._build_inline_field("虚化圆角", self.slider_blurfill_radius)
        self.border_advanced_body.addWidget(self.blurfill_radius_field)
        self.check_auto_palette = QCheckBox("自动匹配中国色背景")
        self.check_auto_palette.setChecked(True)
        self.check_auto_palette.stateChanged.connect(self._handle_auto_palette_change)
        self.border_advanced_body.addWidget(self.check_auto_palette)
        self.combo_auto_palette_candidate = QComboBox()
        self.combo_auto_palette_candidate.addItem("候选 1：代表色直匹配", 0)
        self.combo_auto_palette_candidate.addItem("候选 2：协调优先", 1)
        self.combo_auto_palette_candidate.addItem("候选 3：经典近邻", 2)
        self.combo_auto_palette_candidate.currentIndexChanged.connect(self._handle_auto_palette_candidate_change)
        self.border_advanced_body.addWidget(self._build_inline_field("自动配色候选", self.combo_auto_palette_candidate))
        palette_swatch_row = QHBoxLayout()
        palette_swatch_row.setSpacing(8)
        self.auto_palette_swatch_buttons = []
        for index in range(3):
            swatch_button = QPushButton()
            swatch_button.setObjectName("paletteSwatch")
            swatch_button.setToolTip(f"切换到候选 {index + 1}")
            swatch_button.clicked.connect(lambda _, idx=index: self._select_auto_palette_candidate(idx))
            self.auto_palette_swatch_buttons.append(swatch_button)
            palette_swatch_row.addWidget(swatch_button)
        palette_swatch_row.addStretch()
        self.border_advanced_body.addLayout(palette_swatch_row)
        self.label_auto_palette = QLabel("载入图片后会根据画面色系自动匹配中国色背景")
        self.label_auto_palette.setObjectName("hintText")
        self.label_auto_palette.setWordWrap(True)
        self.border_advanced_body.addWidget(self.label_auto_palette)
        layout.addWidget(border_card)

        watermark_card, watermark_body, _, _ = self._create_panel_card(
            "水印内容",
            "可自由选择输出哪些 EXIF 信息，未勾选的字段不会进入水印。",
        )
        self.check_exif = QCheckBox("显示 EXIF 信息")
        self.check_exif.setChecked(True)
        self.check_exif.stateChanged.connect(self._toggle_exif_fields)
        self.check_exif.stateChanged.connect(self.update_preview)
        watermark_body.addWidget(self.check_exif)

        exif_hint = QLabel("EXIF 字段")
        exif_hint.setObjectName("sectionSubtitle")
        watermark_body.addWidget(exif_hint)

        exif_grid_container = QFrame()
        exif_grid_layout = QGridLayout(exif_grid_container)
        exif_grid_layout.setContentsMargins(0, 0, 0, 0)
        exif_grid_layout.setHorizontalSpacing(12)
        exif_grid_layout.setVerticalSpacing(10)

        for index, field in enumerate(DEFAULT_EXIF_FIELDS):
            checkbox = QCheckBox(EXIF_FIELD_LABELS[field])
            checkbox.setChecked(field in DEFAULT_SELECTED_EXIF_FIELDS)
            checkbox.stateChanged.connect(self.update_preview)
            self.exif_checkboxes[field] = checkbox
            exif_grid_layout.addWidget(checkbox, index // 2, index % 2)

        watermark_body.addWidget(exif_grid_container)

        custom_label = QLabel("自定义文字")
        custom_label.setObjectName("sectionSubtitle")
        watermark_body.addWidget(custom_label)

        self.input_custom_text = QLineEdit()
        self.input_custom_text.setPlaceholderText("例如：Shot on Nikon Z5 / By Trae")
        self.input_custom_text.textChanged.connect(self.schedule_preview_update)
        self.input_custom_text.editingFinished.connect(self.update_preview)
        watermark_body.addWidget(self.input_custom_text)

        self.signature_section_body, self.signature_section_toggle = self._create_inline_collapsible_section(
            watermark_body,
            "本地签名库",
            expanded=False,
        )

        self.signature_image_hint = QLabel("未导入 PNG 签名")
        self.signature_image_hint.setObjectName("hintText")
        self.signature_image_hint.setWordWrap(True)
        self.signature_section_body.addWidget(self.signature_image_hint)

        self.combo_signature_library = QComboBox()
        self.combo_signature_library.currentIndexChanged.connect(self._handle_signature_library_change)
        self.signature_section_body.addWidget(self._build_inline_field("本地签名库", self.combo_signature_library))

        signature_image_row = QHBoxLayout()
        signature_image_row.setSpacing(10)
        self.btn_import_signature = ModernButton("导入 PNG 签名")
        self.btn_import_signature.clicked.connect(self.import_signature_image)
        self.btn_clear_signature = ModernButton("清除 PNG")
        self.btn_clear_signature.clicked.connect(self.clear_signature_image)
        self.btn_clear_signature.setEnabled(False)
        self.btn_delete_signature = ModernButton("删除当前签名")
        self.btn_delete_signature.clicked.connect(self.delete_current_signature_from_library)
        self.btn_delete_signature.setEnabled(False)
        signature_image_row.addWidget(self.btn_import_signature)
        signature_image_row.addWidget(self.btn_clear_signature)
        signature_image_row.addWidget(self.btn_delete_signature)
        self.signature_section_body.addLayout(signature_image_row)
        self.btn_toggle_signature_controls = ModernButton("展开 PNG 调整")
        self.btn_toggle_signature_controls.clicked.connect(self.toggle_signature_image_controls)
        self.signature_section_body.addWidget(self.btn_toggle_signature_controls)

        self.signature_image_controls_frame = QFrame()
        signature_controls_layout = QVBoxLayout(self.signature_image_controls_frame)
        signature_controls_layout.setContentsMargins(0, 0, 0, 0)
        signature_controls_layout.setSpacing(10)

        self.slider_signature_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_signature_scale.setRange(20, 200)
        self.slider_signature_scale.setValue(100)
        self.slider_signature_scale.sliderReleased.connect(self.update_preview)
        signature_controls_layout.addWidget(self._build_inline_field("PNG 缩放", self.slider_signature_scale))

        self.slider_signature_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_signature_opacity.setRange(10, 100)
        self.slider_signature_opacity.setValue(100)
        self.slider_signature_opacity.sliderReleased.connect(self.update_preview)
        signature_controls_layout.addWidget(self._build_inline_field("PNG 透明度", self.slider_signature_opacity))

        self.slider_signature_offset_x = QSlider(Qt.Orientation.Horizontal)
        self.slider_signature_offset_x.setRange(-100, 100)
        self.slider_signature_offset_x.setValue(0)
        self.slider_signature_offset_x.sliderReleased.connect(self.update_preview)
        signature_controls_layout.addWidget(self._build_inline_field("PNG 水平偏移", self.slider_signature_offset_x))

        self.slider_signature_offset_y = QSlider(Qt.Orientation.Horizontal)
        self.slider_signature_offset_y.setRange(-100, 100)
        self.slider_signature_offset_y.setValue(0)
        self.slider_signature_offset_y.sliderReleased.connect(self.update_preview)
        signature_controls_layout.addWidget(self._build_inline_field("PNG 垂直偏移", self.slider_signature_offset_y))

        self.btn_reset_signature_image_controls = ModernButton("重置 PNG 控制")
        self.btn_reset_signature_image_controls.clicked.connect(self.reset_signature_image_controls)
        signature_controls_layout.addWidget(self.btn_reset_signature_image_controls)

        self.signature_image_controls_frame.setVisible(False)
        self.signature_section_body.addWidget(self.signature_image_controls_frame)

        self.watermark_advanced_body, self.watermark_advanced_toggle = self._create_inline_collapsible_section(
            watermark_body,
            "水印排版",
            expanded=False,
        )

        self.combo_signature_font = QComboBox()
        self.combo_exif_font = QComboBox()
        self.font_preset_keys = list(FONT_PRESETS.keys())

        for key in self.font_preset_keys:
            label = FONT_PRESETS[key]["label"]
            signature_label = self._get_signature_font_label(key, label)
            self.combo_signature_font.addItem(signature_label, key)
            self.combo_exif_font.addItem(label, key)

        self._set_combo_to_value(self.combo_signature_font, DEFAULT_SIGNATURE_FONT)
        self._set_combo_to_value(self.combo_exif_font, DEFAULT_EXIF_FONT)
        self.combo_signature_font.currentIndexChanged.connect(self.update_preview)
        self.combo_exif_font.currentIndexChanged.connect(self.update_preview)

        self.watermark_advanced_body.addWidget(self._build_inline_field("签名字体", self.combo_signature_font))
        self.watermark_advanced_body.addWidget(self._build_inline_field("EXIF 字体", self.combo_exif_font))

        self.slider_signature_text_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_signature_text_scale.setRange(70, 220)
        self.slider_signature_text_scale.setValue(145)
        self.slider_signature_text_scale.sliderReleased.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("签名字号", self.slider_signature_text_scale))

        self.slider_exif_text_scale = QSlider(Qt.Orientation.Horizontal)
        self.slider_exif_text_scale.setRange(70, 220)
        self.slider_exif_text_scale.setValue(125)
        self.slider_exif_text_scale.sliderReleased.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("EXIF 字号", self.slider_exif_text_scale))

        self.combo_portrait_layout = QComboBox()
        self.combo_portrait_layout.addItem("智能侧边（竖图推荐）", "auto")
        self.combo_portrait_layout.addItem("底部显示", "bottom")
        self.combo_portrait_layout.addItem("右侧显示", "right")
        self.combo_portrait_layout.addItem("左侧显示", "left")
        self.combo_portrait_layout.currentIndexChanged.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("竖图信息位置", self.combo_portrait_layout))

        self.combo_text_anchor = QComboBox()
        self.combo_text_anchor.addItem("自动", "auto")
        self.combo_text_anchor.addItem("左对齐", "left")
        self.combo_text_anchor.addItem("居中", "center")
        self.combo_text_anchor.addItem("右对齐", "right")
        self.combo_text_anchor.currentIndexChanged.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("文字对齐", self.combo_text_anchor))

        self.slider_offset_x = QSlider(Qt.Orientation.Horizontal)
        self.slider_offset_x.setRange(-100, 100)
        self.slider_offset_x.setValue(0)
        self.slider_offset_x.sliderReleased.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("水平偏移", self.slider_offset_x))

        self.slider_offset_y = QSlider(Qt.Orientation.Horizontal)
        self.slider_offset_y.setRange(-100, 100)
        self.slider_offset_y.setValue(0)
        self.slider_offset_y.sliderReleased.connect(self.update_preview)
        self.watermark_advanced_body.addWidget(self._build_inline_field("垂直偏移", self.slider_offset_y))

        self.btn_reset_offsets = ModernButton("重置偏移")
        self.btn_reset_offsets.clicked.connect(self.reset_text_offsets)
        self.watermark_advanced_body.addWidget(self.btn_reset_offsets)

        self.watermark_advanced_body.addLayout(self._build_labeled_color_row("文字颜色", "btn_text_color", self.choose_text_color))
        layout.addWidget(watermark_card)

        preset_card, preset_body, _, _ = self._create_panel_card(
            "样式预设",
            "保存当前视觉样式，便于后续一键复用。",
            collapsible=True,
            expanded=True,
        )
        self.combo_style_preset = QComboBox()
        self.combo_style_preset.currentIndexChanged.connect(self.apply_style_preset)
        preset_body.addWidget(self._build_inline_field("已保存预设", self.combo_style_preset))
        preset_action_row = QHBoxLayout()
        preset_action_row.setSpacing(10)
        self.btn_save_style_preset = ModernButton("保存当前预设")
        self.btn_save_style_preset.clicked.connect(self.save_current_style_preset)
        preset_action_row.addWidget(self.btn_save_style_preset)
        preset_action_row.addStretch()
        preset_body.addLayout(preset_action_row)
        layout.addWidget(preset_card)

        manual_exif_card, manual_exif_body, _, _ = self._create_panel_card(
            "手动补充 EXIF",
            "这里填写的字段会覆盖自动读取结果；留空的字段继续使用图片原始 EXIF。",
            collapsible=True,
            expanded=False,
        )
        manual_grid = QGridLayout()
        manual_grid.setContentsMargins(0, 0, 0, 0)
        manual_grid.setHorizontalSpacing(12)
        manual_grid.setVerticalSpacing(10)

        for index, field in enumerate(DEFAULT_EXIF_FIELDS):
            input_box = QLineEdit()
            input_box.setPlaceholderText(MANUAL_EXIF_PLACEHOLDERS.get(field, ""))
            input_box.textChanged.connect(self.schedule_preview_update)
            input_box.editingFinished.connect(self.update_preview)
            self.manual_exif_inputs[field] = input_box
            manual_grid.addWidget(
                self._build_inline_field(EXIF_FIELD_LABELS[field], input_box),
                index // 2,
                index % 2,
            )

        manual_exif_body.addLayout(manual_grid)
        layout.addWidget(manual_exif_card)

        export_card, export_body, _, _ = self._create_panel_card(
            "高级导出",
            "控制输出格式、JPEG 质量、尺寸限制和是否保留原 EXIF。",
            collapsible=True,
            expanded=False,
        )
        self.combo_output_format = QComboBox()
        self.combo_output_format.addItem("JPEG", "jpeg")
        self.combo_output_format.addItem("PNG", "png")
        export_body.addWidget(self._build_inline_field("输出格式", self.combo_output_format))

        self.input_quality = QLineEdit()
        self.input_quality.setPlaceholderText("JPEG 质量，默认 95")
        self.input_quality.setText("95")
        self.input_quality.editingFinished.connect(self.update_preview)
        export_body.addWidget(self._build_inline_field("JPEG 质量", self.input_quality))

        self.input_max_width = QLineEdit()
        self.input_max_width.setPlaceholderText("最长边限制，0 为原始尺寸")
        self.input_max_width.setText("0")
        self.input_max_width.editingFinished.connect(self.update_preview)
        export_body.addWidget(self._build_inline_field("最长边限制", self.input_max_width))

        self.check_keep_exif = QCheckBox("导出时保留原图 EXIF（JPEG）")
        self.check_keep_exif.setChecked(True)
        export_body.addWidget(self.check_keep_exif)
        layout.addWidget(export_card)

        theme_card, theme_body, _, _ = self._create_panel_card(
            "界面主题",
            "可切换浅色与暗色主题，样式预设也会建议一个默认主题。",
            collapsible=True,
            expanded=False,
        )
        self.combo_theme = QComboBox()
        self.combo_theme.addItem("浅色", "light")
        self.combo_theme.addItem("暗色", "dark")
        self.combo_theme.currentIndexChanged.connect(self._handle_theme_change)
        theme_body.addWidget(self._build_inline_field("主题", self.combo_theme))
        layout.addWidget(theme_card)

        tips_card, tips_body, _, _ = self._create_panel_card(
            "当前能力",
            "不同边框风格都会根据文字数量自动换行，竖图和长文本也能保持完整显示。",
            collapsible=True,
            expanded=False,
        )
        tips_body.addWidget(self._make_hint_label("1. 可单独控制相机、镜头、焦距、光圈、快门、ISO、时间。"))
        tips_body.addWidget(self._make_hint_label("2. 预览使用缩略图快速渲染，导出时会重新处理原始分辨率。"))
        tips_body.addWidget(self._make_hint_label("3. 右侧设置区支持滚动，小窗口下也不会挤压控件。"))
        tips_body.addWidget(self._make_hint_label("4. 现已支持样式预设、虚化填充边框、批量导出和定位偏移。"))
        layout.addWidget(tips_card)

        layout.addStretch()

        footer = QLabel("Designed for flexible EXIF watermark layouts")
        footer.setObjectName("hintText")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)

        return scroll

    def _create_panel_card(self, title_text, subtitle_text, collapsible=False, expanded=True):
        card = QFrame()
        card.setObjectName("panelCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(10)
        title = QLabel(title_text)
        title.setObjectName("sectionTitle")
        header_row.addWidget(title)
        header_row.addStretch()

        toggle_button = None
        if collapsible:
            toggle_button = QPushButton()
            toggle_button.setObjectName("compactToggle")
            toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
            toggle_button.setFixedHeight(28)
            toggle_button.setMinimumWidth(74)
            header_row.addWidget(toggle_button)

        subtitle = QLabel(subtitle_text)
        subtitle.setObjectName("sectionSubtitle")
        subtitle.setWordWrap(True)

        layout.addLayout(header_row)
        layout.addWidget(subtitle)
        body = QFrame()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(10)
        layout.addWidget(body)

        if collapsible and toggle_button is not None:
            self._set_panel_collapsed(body, toggle_button, expanded)
            toggle_button.clicked.connect(lambda: self._toggle_panel_body(body, toggle_button))

        return card, body_layout, body, toggle_button

    def _set_panel_collapsed(self, body, button, expanded):
        body.setVisible(expanded)
        button.setText("收起" if expanded else "展开")

    def _toggle_panel_body(self, body, button):
        self._set_panel_collapsed(body, button, not body.isVisible())

    def _create_inline_collapsible_section(self, parent_layout, title_text, expanded=False):
        container = QFrame()
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(10)
        title = QLabel(title_text)
        title.setObjectName("sectionSubtitle")
        toggle_button = QPushButton()
        toggle_button.setObjectName("compactToggle")
        toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        toggle_button.setFixedHeight(28)
        toggle_button.setMinimumWidth(74)
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(toggle_button)
        container_layout.addLayout(header_row)

        body = QFrame()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(10)
        container_layout.addWidget(body)

        self._set_panel_collapsed(body, toggle_button, expanded)
        toggle_button.clicked.connect(lambda: self._toggle_panel_body(body, toggle_button))
        parent_layout.addWidget(container)
        return body_layout, toggle_button

    def _build_inline_field(self, label_text, widget):
        container = QFrame()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        label = QLabel(label_text)
        label.setObjectName("sectionSubtitle")
        layout.addWidget(label)
        layout.addWidget(widget)
        return container

    def _build_labeled_color_row(self, text, attr_name, handler):
        row = QHBoxLayout()
        row.setSpacing(10)

        label = QLabel(text)
        label.setObjectName("sectionSubtitle")
        button = QPushButton()
        button.setObjectName("colorButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(handler)
        setattr(self, attr_name, button)

        row.addWidget(label)
        row.addStretch()
        row.addWidget(button)
        return row

    def _make_hint_label(self, text):
        label = QLabel(text)
        label.setObjectName("hintText")
        label.setWordWrap(True)
        return label

    def _update_color_button(self, button, rgb, alpha_pct=None):
        alpha = 255 if alpha_pct is None else int(round(max(0, min(100, alpha_pct)) * 2.55))
        color = QColor(rgb[0], rgb[1], rgb[2], alpha)
        bg_css = f"rgba({color.red()}, {color.green()}, {color.blue()}, {color.alphaF():.3f})"
        border_idle = "rgba(148, 163, 184, 0.42)" if self.current_theme == "dark" else "rgba(15, 23, 42, 0.12)"
        border_hover = "rgba(96, 165, 250, 0.75)" if self.current_theme == "dark" else "rgba(37, 99, 235, 0.55)"
        button.setStyleSheet(
            f"QPushButton#colorButton {{ background: {bg_css}; border: 2px solid {border_idle}; }}"
            f"QPushButton#colorButton:hover {{ background: {bg_css}; border: 2px solid {border_hover}; }}"
        )
        if alpha_pct is not None:
            button.setToolTip(f"{rgb} / {int(alpha_pct)}%")

    def _update_palette_swatch_buttons(self, candidates=None, selected_index=None):
        candidates = candidates if candidates is not None else self.current_auto_palette_candidates
        selected_index = int(self.combo_auto_palette_candidate.currentData() or 0) if selected_index is None else int(selected_index)
        dark_border = "rgba(15, 23, 42, 0.85)" if self.current_theme == "light" else "rgba(226, 232, 240, 0.92)"
        muted_border = "rgba(148, 163, 184, 0.42)" if self.current_theme == "dark" else "rgba(15, 23, 42, 0.12)"
        active_border = "rgba(37, 99, 235, 0.95)" if self.current_theme == "light" else "rgba(96, 165, 250, 0.95)"
        empty_bg = "#1E293B" if self.current_theme == "dark" else "#E5E7EB"
        empty_border = "#475569" if self.current_theme == "dark" else "#CBD5E1"
        for index, button in enumerate(getattr(self, "auto_palette_swatch_buttons", [])):
            candidate = candidates[index] if index < len(candidates) else None
            if not candidate:
                button.setEnabled(False)
                button.setToolTip(f"候选 {index + 1} 暂无结果")
                button.setStyleSheet(
                    f"QPushButton#paletteSwatch {{ background: {empty_bg}; border: 1px dashed {empty_border}; }}"
                )
                continue
            rgb = tuple(candidate["rgb"])
            border_color = active_border if index == selected_index else (dark_border if rgb_luminance(rgb) > 0.65 else muted_border)
            border_width = 3 if index == selected_index else 1
            button.setEnabled(True)
            button.setToolTip(f"{candidate['label']} | {candidate['name']} {candidate['hex']}")
            button.setStyleSheet(
                "QPushButton#paletteSwatch {"
                f"background: rgb({rgb[0]}, {rgb[1]}, {rgb[2]});"
                f"border: {border_width}px solid {border_color};"
                "}"
            )

    def _select_auto_palette_candidate(self, index):
        if not hasattr(self, "combo_auto_palette_candidate"):
            return
        combo_index = self.combo_auto_palette_candidate.findData(index)
        if combo_index < 0:
            return
        if combo_index != self.combo_auto_palette_candidate.currentIndex():
            self.combo_auto_palette_candidate.setCurrentIndex(combo_index)
            return
        if self.check_auto_palette.isChecked() and self.current_image_path:
            self._apply_auto_palette()
            self.update_preview()

    def _set_combo_to_value(self, combo_box, value):
        index = combo_box.findData(value)
        if index >= 0:
            combo_box.setCurrentIndex(index)

    def _get_signature_font_label(self, key, label):
        if key in {"signature", "cn_handwritten", "modern_cn", "serif", "elegant"}:
            return f"{label}（适配中文）"
        return label

    def _ensure_app_storage(self):
        os.makedirs(SIGNATURE_LIBRARY_DIR, exist_ok=True)

    def _get_saved_signature_paths(self):
        if not os.path.exists(SIGNATURE_LIBRARY_DIR):
            return []
        signature_files = []
        for file_name in os.listdir(SIGNATURE_LIBRARY_DIR):
            if file_name.lower().endswith(".png"):
                full_path = os.path.join(SIGNATURE_LIBRARY_DIR, file_name)
                if os.path.isfile(full_path):
                    signature_files.append(full_path)
        return sorted(signature_files, key=lambda path: os.path.basename(path).lower())

    def _load_custom_style_presets(self):
        self.custom_style_presets = {}
        if os.path.exists(CUSTOM_STYLE_PRESETS_PATH):
            try:
                with open(CUSTOM_STYLE_PRESETS_PATH, "r", encoding="utf-8") as file:
                    loaded = json.load(file)
                if isinstance(loaded, dict):
                    self.custom_style_presets = loaded
            except Exception:
                self.custom_style_presets = {}
        self._refresh_style_preset_combo()

    def _save_custom_style_presets(self):
        try:
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            with open(CUSTOM_STYLE_PRESETS_PATH, "w", encoding="utf-8") as file:
                json.dump(self.custom_style_presets, file, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _refresh_style_preset_combo(self, selected_data=None):
        if not hasattr(self, "combo_style_preset"):
            return

        selected_data = self.combo_style_preset.currentData() if selected_data is None else selected_data
        self.combo_style_preset.blockSignals(True)
        self.combo_style_preset.clear()
        self.combo_style_preset.addItem("手动设置", "")
        for key, preset in STYLE_PRESETS.items():
            self.combo_style_preset.addItem(preset["label"], f"builtin:{key}")
        for key, preset in sorted(self.custom_style_presets.items(), key=lambda item: item[1].get("label", item[0]).lower()):
            self.combo_style_preset.addItem(f"{preset.get('label', key)}（自定义）", f"custom:{key}")
        self._set_combo_to_value(self.combo_style_preset, selected_data)
        self.combo_style_preset.blockSignals(False)

    def _split_preset_data(self, preset_data):
        if not preset_data or ":" not in str(preset_data):
            return None, None
        source, key = str(preset_data).split(":", 1)
        return source, key

    def _capture_style_preset_config(self):
        return {
            "filter": self.combo_filter.currentData(),
            "border_style": self.combo_border.currentData(),
            "border_color": list(self.current_border_color),
            "border_opacity": self.current_border_opacity,
            "border_scale": self.slider_border_scale.value(),
            "border_ratio": self.slider_border_ratio.value(),
            "text_gap": self.slider_text_gap.value(),
            "blurfill_corner_radius": self.slider_blurfill_radius.value(),
            "text_color": list(self.current_text_color),
            "signature_font": self.combo_signature_font.currentData(),
            "exif_font": self.combo_exif_font.currentData(),
            "signature_text_scale": self.slider_signature_text_scale.value(),
            "exif_text_scale": self.slider_exif_text_scale.value(),
            "portrait_text_layout": self.combo_portrait_layout.currentData(),
            "text_anchor": self.combo_text_anchor.currentData(),
            "auto_palette": self.check_auto_palette.isChecked(),
            "auto_palette_candidate": self.combo_auto_palette_candidate.currentData(),
        }

    def _generate_custom_preset_key(self, name):
        base_key = "".join(char.lower() if char.isalnum() else "_" for char in name).strip("_") or "preset"
        key = base_key
        suffix = 2
        while key in self.custom_style_presets:
            key = f"{base_key}_{suffix}"
            suffix += 1
        return key

    def save_current_style_preset(self):
        name, accepted = QInputDialog.getText(self, "保存样式预设", "请输入预设名称：")
        name = (name or "").strip()
        if not accepted or not name:
            return

        key = self._generate_custom_preset_key(name)
        self.custom_style_presets[key] = {
            "label": name,
            **self._capture_style_preset_config(),
        }
        self._save_custom_style_presets()
        combo_value = f"custom:{key}"
        self._refresh_style_preset_combo(combo_value)
        self._set_combo_to_value(self.combo_style_preset, combo_value)
        self.statusBar().showMessage(f"已保存样式预设：{name}", 2000)

    def _refresh_signature_library(self, selected_path=None):
        current_path = selected_path if selected_path is not None else self.signature_image_path
        signatures = self._get_saved_signature_paths()
        self.combo_signature_library.blockSignals(True)
        self.combo_signature_library.clear()
        self.combo_signature_library.addItem("未选择本地签名", "")
        for path in signatures:
            self.combo_signature_library.addItem(os.path.basename(path), path)
        target_index = self.combo_signature_library.findData(current_path)
        self.combo_signature_library.setCurrentIndex(target_index if target_index >= 0 else 0)
        self.combo_signature_library.blockSignals(False)

    def _load_persisted_state(self):
        self._refresh_signature_library("")
        if not os.path.exists(APP_STATE_PATH):
            return
        try:
            with open(APP_STATE_PATH, "r", encoding="utf-8") as file:
                state = json.load(file)
        except Exception:
            return

        signature_path = state.get("signature_image_path", "")
        if signature_path and os.path.exists(signature_path):
            self.signature_image_path = signature_path
            self.signature_image_controls_frame.setVisible(False)
            self.btn_toggle_signature_controls.setText("展开 PNG 调整")
            self._refresh_signature_library(signature_path)
        auto_palette_candidate = state.get("auto_palette_candidate", 0)
        self._set_combo_to_value(self.combo_auto_palette_candidate, auto_palette_candidate)

    def _save_persisted_state(self):
        state = {
            "signature_image_path": self.signature_image_path,
            "auto_palette_candidate": self.combo_auto_palette_candidate.currentData(),
        }
        try:
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            with open(APP_STATE_PATH, "w", encoding="utf-8") as file:
                json.dump(state, file, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _copy_signature_to_library(self, source_path):
        if not source_path or not os.path.exists(source_path):
            raise FileNotFoundError("签名文件不存在")

        file_name = os.path.basename(source_path)
        base_name, extension = os.path.splitext(file_name)
        candidate_path = os.path.join(SIGNATURE_LIBRARY_DIR, file_name)
        counter = 1

        while os.path.exists(candidate_path):
            try:
                if os.path.samefile(source_path, candidate_path):
                    return candidate_path
            except Exception:
                pass
            candidate_path = os.path.join(SIGNATURE_LIBRARY_DIR, f"{base_name}_{counter}{extension}")
            counter += 1

        self._trim_signature_image(source_path, candidate_path)
        return candidate_path

    def _trim_signature_image(self, source_path, target_path):
        with Image.open(source_path) as signature:
            signature = signature.convert("RGBA")
            alpha = signature.getchannel("A").point(lambda value: 255 if value > 10 else 0)
            bbox = alpha.getbbox()

            if bbox is None:
                rgb = signature.convert("RGB")
                background_color = rgb.getpixel((0, 0))
                background = Image.new("RGB", rgb.size, background_color)
                diff = ImageChops.difference(rgb, background)
                bbox = diff.getbbox()

            if bbox is None:
                raise ValueError("签名图片未检测到有效内容，请确认 PNG 中存在可见笔画")

            pad = max(2, int(round(max(signature.size) * 0.015)))
            left = max(bbox[0] - pad, 0)
            top = max(bbox[1] - pad, 0)
            right = min(bbox[2] + pad, signature.size[0])
            bottom = min(bbox[3] + pad, signature.size[1])
            cropped = signature.crop((left, top, right, bottom))
            cropped.save(target_path, format="PNG")

    def _update_signature_image_hint(self):
        if self.signature_image_path:
            self.signature_image_hint.setText(f"已保存到本地：{os.path.basename(self.signature_image_path)}")
            self.btn_clear_signature.setEnabled(True)
            self.btn_delete_signature.setEnabled(True)
            self.btn_toggle_signature_controls.setEnabled(True)
        else:
            self.signature_image_hint.setText("未导入 PNG 签名")
            self.btn_clear_signature.setEnabled(False)
            self.btn_delete_signature.setEnabled(False)
            self.signature_image_controls_frame.setVisible(False)
            self.btn_toggle_signature_controls.setText("展开 PNG 调整")
            self.btn_toggle_signature_controls.setEnabled(False)

    def _handle_signature_library_change(self, *_):
        selected_path = self.combo_signature_library.currentData()
        if selected_path and os.path.exists(selected_path):
            self.signature_image_path = selected_path
            self._save_persisted_state()
            self._update_signature_image_hint()
            self.signature_image_controls_frame.setVisible(False)
            self.btn_toggle_signature_controls.setText("展开 PNG 调整")
            self.update_preview()
        elif not selected_path and self.signature_image_path:
            self.clear_signature_image()

    def _apply_theme(self, theme):
        self.current_theme = theme or "light"
        self.setStyleSheet(DARK_WINDOW_STYLESHEET if self.current_theme == "dark" else WINDOW_STYLESHEET)
        if hasattr(self, "btn_color"):
            self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
        if hasattr(self, "btn_text_color"):
            self._update_color_button(self.btn_text_color, self.current_text_color)
        if hasattr(self, "auto_palette_swatch_buttons"):
            self._update_palette_swatch_buttons()

    def _handle_theme_change(self, *_):
        self._apply_theme(self.combo_theme.currentData())

    def _get_effective_border_background(self):
        style = self.combo_border.currentData() if hasattr(self, "combo_border") else "simple"
        base_rgb = (20, 20, 20) if style in {"film", "blurfill"} else (255, 255, 255)
        opacity = max(0.0, min(1.0, self.current_border_opacity / 100.0))
        return tuple(
            int(round(base_channel * (1.0 - opacity) + border_channel * opacity))
            for border_channel, base_channel in zip(self.current_border_color, base_rgb)
        )

    def _filter_text_color_for_background(self, preferred_color):
        preferred_color = tuple(preferred_color or self.default_dark_text_color)
        background_rgb = self._get_effective_border_background()
        recommended = get_contrasting_text_color(background_rgb)
        if recommended == self.default_dark_text_color and rgb_luminance(preferred_color) > 0.55:
            return self.default_dark_text_color
        if recommended == self.default_film_text_color and rgb_luminance(preferred_color) < 0.28:
            return self.default_film_text_color
        return preferred_color

    def _get_default_text_color_for_style(self):
        preferred = self.default_film_text_color if self.combo_border.currentData() in {"film", "blurfill"} else self.default_dark_text_color
        return self._filter_text_color_for_background(preferred)

    def apply_style_preset(self, *_):
        preset_data = self.combo_style_preset.currentData()
        source, key = self._split_preset_data(preset_data)
        if source == "builtin":
            preset = STYLE_PRESETS.get(key)
        elif source == "custom":
            preset = self.custom_style_presets.get(key)
        else:
            preset = None
        if not preset:
            return
        self._set_combo_to_value(self.combo_filter, preset.get("filter", "original"))
        self._set_combo_to_value(self.combo_border, preset.get("border_style", "simple"))
        self._set_combo_to_value(self.combo_signature_font, preset.get("signature_font", DEFAULT_SIGNATURE_FONT))
        self._set_combo_to_value(self.combo_exif_font, preset.get("exif_font", DEFAULT_EXIF_FONT))
        self._set_combo_to_value(self.combo_portrait_layout, preset.get("portrait_text_layout", "auto"))
        self._set_combo_to_value(self.combo_text_anchor, preset.get("text_anchor", "auto"))
        self.current_border_color = tuple(preset.get("border_color", self.current_border_color))
        self.current_border_opacity = int(preset.get("border_opacity", self.current_border_opacity))
        self.slider_border_opacity.setValue(self.current_border_opacity)
        self.slider_border_scale.setValue(int(preset.get("border_scale", self.slider_border_scale.value())))
        self.slider_border_ratio.setValue(int(preset.get("border_ratio", self.slider_border_ratio.value())))
        self.slider_text_gap.setValue(int(preset.get("text_gap", self.slider_text_gap.value())))
        self.slider_blurfill_radius.setValue(int(preset.get("blurfill_corner_radius", self.slider_blurfill_radius.value())))
        self.slider_signature_text_scale.setValue(int(preset.get("signature_text_scale", self.slider_signature_text_scale.value())))
        self.slider_exif_text_scale.setValue(int(preset.get("exif_text_scale", self.slider_exif_text_scale.value())))
        self.check_auto_palette.setChecked(bool(preset.get("auto_palette", self.check_auto_palette.isChecked())))
        self._set_combo_to_value(
            self.combo_auto_palette_candidate,
            int(preset.get("auto_palette_candidate", self.combo_auto_palette_candidate.currentData() or 0)),
        )
        preferred_text_color = tuple(preset.get("text_color", self.current_text_color))
        self.current_text_color = self._filter_text_color_for_background(preferred_text_color)
        self.current_auto_text_color = self.current_text_color
        self.text_color_overridden = False
        self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
        self._update_color_button(self.btn_text_color, self.current_text_color)
        self._auto_apply_palette_if_needed()
        self.update_preview()

    def _handle_border_style_change(self, *_):
        self._update_style_specific_controls()
        if hasattr(self, "check_auto_palette") and self.check_auto_palette.isChecked() and self.current_image_path:
            self._apply_auto_palette()
        else:
            auto_color = self._get_default_text_color_for_style()
            if not self.text_color_overridden or self.current_text_color == self.current_auto_text_color:
                self.current_text_color = auto_color
                self._update_color_button(self.btn_text_color, self.current_text_color)
            self.current_auto_text_color = auto_color
        self.update_preview()

    def _update_style_specific_controls(self):
        is_blurfill = self.combo_border.currentData() == "blurfill"
        if hasattr(self, "blurfill_radius_field"):
            self.blurfill_radius_field.setVisible(is_blurfill)

    def _handle_border_opacity_changed(self, value):
        self.current_border_opacity = value
        self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
        if hasattr(self, "check_auto_palette") and self.check_auto_palette.isChecked() and self.current_image_path:
            self._apply_auto_palette()
        elif not self.text_color_overridden or self.current_text_color == self.current_auto_text_color:
            self.current_auto_text_color = self._get_default_text_color_for_style()
            self.current_text_color = self.current_auto_text_color
            self._update_color_button(self.btn_text_color, self.current_text_color)

    def _handle_auto_palette_change(self, *_):
        if self.check_auto_palette.isChecked():
            self._auto_apply_palette_if_needed()
        else:
            self.label_auto_palette.setText("已关闭自动配色，可手动选择边框颜色")
            if not self.text_color_overridden or self.current_text_color == self.current_auto_text_color:
                self.current_auto_text_color = self._get_default_text_color_for_style()
                self.current_text_color = self.current_auto_text_color
                self._update_color_button(self.btn_text_color, self.current_text_color)
        self.update_preview()

    def _handle_auto_palette_candidate_change(self, *_):
        self._update_palette_swatch_buttons(selected_index=self.combo_auto_palette_candidate.currentData() or 0)
        if self.check_auto_palette.isChecked() and self.current_image_path:
            self._apply_auto_palette()
            self.update_preview()

    def _load_image_for_palette(self):
        if not self.current_image_path or not os.path.exists(self.current_image_path):
            return None
        try:
            with Image.open(self.current_image_path) as original:
                return ImageOps.exif_transpose(original).convert("RGB")
        except Exception:
            return None

    def _auto_apply_palette_if_needed(self):
        if not hasattr(self, "check_auto_palette") or not self.check_auto_palette.isChecked():
            return
        self._apply_auto_palette()

    def _apply_auto_palette(self):
        image = self._load_image_for_palette()
        if image is None:
            self.current_auto_palette_candidates = []
            self._update_palette_swatch_buttons([], selected_index=self.combo_auto_palette_candidate.currentData() or 0)
            if hasattr(self, "label_auto_palette"):
                self.label_auto_palette.setText("载入图片后会根据画面色系自动匹配中国色背景")
            return

        candidate_index = int(self.combo_auto_palette_candidate.currentData() or 0)
        candidates = recommend_zhongguose_candidates(image, self.combo_border.currentData())
        self.current_auto_palette_candidates = candidates
        self._update_palette_swatch_buttons(candidates, candidate_index)
        if not candidates:
            recommended = recommend_zhongguose_palette(image, self.combo_border.currentData(), candidate_index)
        else:
            candidate_index = max(0, min(candidate_index, len(candidates) - 1))
            recommended = candidates[candidate_index]
        self.current_border_color = tuple(recommended["rgb"])
        self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
        self.label_auto_palette.setText(
            f"{recommended['label']}：{recommended['name']} {recommended['hex']}；{recommended['description']}"
        )
        self.current_auto_text_color = self._filter_text_color_for_background(tuple(recommended["text_color"]))
        if not self.text_color_overridden or self.current_text_color == self.current_auto_text_color:
            self.current_text_color = self.current_auto_text_color
            self._update_color_button(self.btn_text_color, self.current_text_color)

    def _toggle_exif_fields(self, *_):
        enabled = self.check_exif.isChecked()
        for checkbox in self.exif_checkboxes.values():
            checkbox.setEnabled(enabled)
        for input_box in self.manual_exif_inputs.values():
            input_box.setEnabled(enabled)

    def schedule_preview_update(self, *_):
        if not self.current_image_path:
            return
        self.preview_debounce_timer.start()

    def get_selected_exif_fields(self):
        return [field for field, checkbox in self.exif_checkboxes.items() if checkbox.isChecked()]

    def get_manual_exif_values(self):
        return {
            field: input_box.text().strip()
            for field, input_box in self.manual_exif_inputs.items()
            if input_box.text().strip()
        }

    def _is_supported_image_path(self, file_path):
        return os.path.splitext(file_path or "")[1].lower() in SUPPORTED_IMAGE_EXTENSIONS

    def _get_displayed_pixmap_rect(self):
        pixmap = self.image_label.pixmap()
        if not pixmap or pixmap.isNull():
            return None
        label_width = self.image_label.width()
        label_height = self.image_label.height()
        pixmap_width = pixmap.width()
        pixmap_height = pixmap.height()
        x = max((label_width - pixmap_width) // 2, 0)
        y = max((label_height - pixmap_height) // 2, 0)
        return (x, y, pixmap_width, pixmap_height)

    def _pil_to_pixmap(self, pil_image):
        if pil_image.mode != "RGBA":
            pil_image = pil_image.convert("RGBA")
        width, height = pil_image.size
        bytes_per_line = width * 4
        data = pil_image.tobytes("raw", "RGBA")
        qimage = QImage(
            data,
            width,
            height,
            bytes_per_line,
            QImage.Format.Format_RGBA8888,
        ).copy()
        return QPixmap.fromImage(qimage)

    def _display_pil_image(self, pil_image):
        if not pil_image:
            return
        try:
            pixmap = self._pil_to_pixmap(pil_image)
            target_size = self.image_label.size()
            if target_size.width() <= 20 or target_size.height() <= 20:
                return
            scaled = pixmap.scaled(
                target_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.image_label.setPixmap(scaled)
            self.image_label.setText("")
        except Exception as error:
            print(f"Display error: {error}")

    def _merge_exif_data(self, exif_data, manual_exif):
        merged = dict(exif_data or {})
        for field, value in (manual_exif or {}).items():
            cleaned = sanitize_exif_text(value)
            if cleaned:
                merged[field] = cleaned
        return merged

    def _get_effective_exif_data(self):
        if not self.current_image_path or not os.path.exists(self.current_image_path):
            return {}
        try:
            with Image.open(self.current_image_path) as original:
                exif_data = get_exif_data(original)
        except Exception:
            exif_data = {}
        self.current_exif_data = self._merge_exif_data(exif_data, self.get_manual_exif_values())
        return self.current_exif_data

    def _build_drag_watermark_groups(self, config):
        exif_fields = config.get("exif_fields") if config.get("show_exif") else []
        groups = build_watermark_groups(
            self._get_effective_exif_data(),
            exif_fields,
            config.get("custom_text", ""),
        )
        if config.get("signature_image_path"):
            groups.insert(
                0,
                {
                    "kind": "image",
                    "path": config.get("signature_image_path"),
                    "font_role": "signature",
                    "scale": config.get("signature_image_scale", 100),
                    "opacity": config.get("signature_image_opacity", 100),
                    "offset": (
                        config.get("signature_image_offset_x", 0),
                        config.get("signature_image_offset_y", 0),
                    ),
                },
            )
        return groups

    def _build_drag_watermark_plan(self, max_size):
        config = self.get_config()
        groups = self._build_drag_watermark_groups(config)
        if not groups:
            return None

        try:
            with Image.open(self.current_image_path) as original:
                preview_img = ImageOps.exif_transpose(original)
                if max_size:
                    preview_img.thumbnail(max_size, Image.Resampling.LANCZOS)
                w, h = preview_img.size
        except Exception:
            return None

        preset = STYLE_PRESETS.get(config.get("style_preset"), {})
        font_config = self.processor._build_font_config(config, preset)
        plan = self.processor.build_watermark_layout_plan(
            preview_img,
            config,
            groups,
            font_config=font_config,
            preset=preset,
        )
        if not plan or not plan.get("layout"):
            return None
        return {
            "config": config,
            "canvas_size": plan["canvas_size"],
            "box": plan["text_box"],
            "layout": plan["layout"],
            "align": plan["align"],
            "text_color": tuple(config.get("text_color") or self.current_text_color),
        }

    def _start_drag_preview(self):
        plan = self._build_drag_watermark_plan(self._get_preview_max_size())
        self.drag_preview_plan = plan
        if not plan:
            self._hide_drag_feedback()
            return

        hidden_config = dict(plan["config"])
        hidden_config["render_watermark"] = False

        try:
            base_preview = self.processor.process_image(
                self.current_image_path,
                hidden_config,
                max_size=self._get_preview_max_size(),
            )
            self._display_pil_image(base_preview)
        except Exception as error:
            print(f"Drag preview setup error: {error}")

    def _queue_drag_preview_update(self):
        if not self.current_image_path:
            return
        self._update_drag_feedback()
        self.statusBar().showMessage(
            f"拖动中：水平偏移 {self.slider_offset_x.value()}，垂直偏移 {self.slider_offset_y.value()}，松手后刷新",
            0,
        )

    def _update_drag_feedback(self):
        rect = self._get_displayed_pixmap_rect()
        plan = self.drag_preview_plan
        if not rect or not plan or not plan.get("layout"):
            self.drag_feedback_box.hide()
            return

        canvas_w, canvas_h = plan["canvas_size"]
        box_x, box_y, box_w, box_h = plan["box"]
        scale = min(rect[2] / max(canvas_w, 1), rect[3] / max(canvas_h, 1))
        target_w = max(int(round(box_w * scale)), 1)
        target_h = max(int(round(box_h * scale)), 1)

        overlay = self.processor.render_layout_overlay(
            {
                "text_box": (0, 0, box_w, box_h),
                "layout": plan["layout"],
                "align": plan["align"],
            },
            plan["text_color"],
            offset=(self.slider_offset_x.value(), self.slider_offset_y.value()),
        )
        if overlay is None:
            self.drag_feedback_box.hide()
            return
        pixmap = self._pil_to_pixmap(overlay)
        if target_w != box_w or target_h != box_h:
            pixmap = pixmap.scaled(
                target_w,
                target_h,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

        self.drag_feedback_box.setGeometry(
            int(rect[0] + round(box_x * scale)),
            int(rect[1] + round(box_y * scale)),
            target_w,
            target_h,
        )
        self.drag_feedback_label.setGeometry(0, 0, target_w, target_h)
        self.drag_feedback_label.setPixmap(pixmap)
        self.drag_feedback_box.show()

    def _hide_drag_feedback(self):
        self.drag_feedback_box.hide()
        self.drag_feedback_label.clear()
        self.drag_preview_plan = None

    def eventFilter(self, watched, event):
        if watched is self.image_label:
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                rect = self._get_displayed_pixmap_rect()
                if not rect:
                    return False
                x, y, width, height = rect
                pos = event.position()
                if x <= pos.x() <= x + width and y <= pos.y() <= y + height:
                    self.preview_drag_active = True
                    self.preview_drag_start_pos = pos
                    self.preview_drag_start_offsets = (
                        self.slider_offset_x.value(),
                        self.slider_offset_y.value(),
                    )
                    self.image_label.setCursor(Qt.CursorShape.ClosedHandCursor)
                    self._start_drag_preview()
                    self._update_drag_feedback()
                    self.statusBar().showMessage("拖动中：松开鼠标即可固定水印位置", 1200)
                    return True

            elif event.type() == QEvent.Type.MouseMove:
                if self.preview_drag_active and self.preview_drag_start_pos is not None:
                    rect = self._get_displayed_pixmap_rect()
                    if not rect:
                        return True
                    _, _, width, height = rect
                    pos = event.position()
                    dx = pos.x() - self.preview_drag_start_pos.x()
                    dy = pos.y() - self.preview_drag_start_pos.y()
                    width = max(width, 1)
                    height = max(height, 1)
                    delta_x = int(round((dx / (width * 0.45)) * 100))
                    delta_y = int(round((dy / (height * 0.45)) * 100))
                    new_x = max(-100, min(100, self.preview_drag_start_offsets[0] + delta_x))
                    new_y = max(-100, min(100, self.preview_drag_start_offsets[1] + delta_y))
                    self.slider_offset_x.setValue(new_x)
                    self.slider_offset_y.setValue(new_y)
                    self._queue_drag_preview_update()
                    return True
                if self._get_displayed_pixmap_rect():
                    self.image_label.setCursor(Qt.CursorShape.OpenHandCursor)

            elif event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                if self.preview_drag_active:
                    self.preview_drag_active = False
                    self.preview_drag_start_pos = None
                    self._hide_drag_feedback()
                    self.image_label.setCursor(Qt.CursorShape.OpenHandCursor if self._get_displayed_pixmap_rect() else Qt.CursorShape.ArrowCursor)
                    self.update_preview()
                    self.statusBar().showMessage("水印位置已更新", 1200)
                    return True

            elif event.type() == QEvent.Type.Leave and not self.preview_drag_active:
                self._hide_drag_feedback()
                self.image_label.setCursor(Qt.CursorShape.ArrowCursor)

        return super().eventFilter(watched, event)

    def _load_image_path(self, file_path):
        if not file_path or not os.path.exists(file_path):
            QMessageBox.warning(self, "打开失败", "图片文件不存在。")
            return
        if not self._is_supported_image_path(file_path):
            QMessageBox.warning(self, "不支持的格式", "仅支持 JPG / JPEG / PNG / WEBP 图片。")
            return

        self.current_image_path = file_path
        self.btn_save.setEnabled(True)
        self._auto_apply_palette_if_needed()
        self.statusBar().showMessage(f"已载入照片：{os.path.basename(file_path)}，正在生成预览...", 2000)
        self.update_preview()

    def open_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择照片",
            "",
            "Images (*.jpg *.jpeg *.png *.webp)",
        )
        if file_path:
            self._load_image_path(file_path)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and self._is_supported_image_path(url.toLocalFile()):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent):
        if not event.mimeData().hasUrls():
            event.ignore()
            return

        for url in event.mimeData().urls():
            if url.isLocalFile():
                local_path = url.toLocalFile()
                if self._is_supported_image_path(local_path):
                    self._load_image_path(local_path)
                    event.acceptProposedAction()
                    return
        QMessageBox.information(self, "拖入失败", "请拖入 JPG / JPEG / PNG / WEBP 图片文件。")
        event.ignore()

    def import_signature_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 PNG 签名",
            "",
            "PNG Images (*.png)",
        )
        if file_path:
            try:
                self.signature_image_path = self._copy_signature_to_library(file_path)
                self._save_persisted_state()
                self._refresh_signature_library(self.signature_image_path)
                self._update_signature_image_hint()
                self.signature_image_controls_frame.setVisible(False)
                self.btn_toggle_signature_controls.setText("展开 PNG 调整")
                self.update_preview()
            except Exception as error:
                QMessageBox.warning(self, "导入失败", f"PNG 签名保存到本地失败：{error}")

    def clear_signature_image(self):
        self.signature_image_path = ""
        self._save_persisted_state()
        self._refresh_signature_library("")
        self._update_signature_image_hint()
        self.update_preview()

    def delete_current_signature_from_library(self):
        if not self.signature_image_path or not os.path.exists(self.signature_image_path):
            self.clear_signature_image()
            return

        file_name = os.path.basename(self.signature_image_path)
        confirm = QMessageBox.question(
            self,
            "删除签名",
            f"确认从本地签名库删除 `{file_name}` 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            os.remove(self.signature_image_path)
        except Exception as error:
            QMessageBox.warning(self, "删除失败", f"无法删除签名文件：{error}")
            return

        self.signature_image_path = ""
        self._save_persisted_state()
        self._refresh_signature_library("")
        self._update_signature_image_hint()
        self.update_preview()

    def reset_signature_image_controls(self):
        self.slider_signature_scale.setValue(100)
        self.slider_signature_opacity.setValue(100)
        self.slider_signature_offset_x.setValue(0)
        self.slider_signature_offset_y.setValue(0)
        self.update_preview()

    def toggle_signature_image_controls(self):
        visible = not self.signature_image_controls_frame.isVisible()
        self.signature_image_controls_frame.setVisible(visible)
        self.btn_toggle_signature_controls.setText("收起 PNG 调整" if visible else "展开 PNG 调整")

    def choose_color(self):
        color = QColorDialog.getColor(
            QColor(self.current_border_color[0], self.current_border_color[1], self.current_border_color[2], int(round(self.current_border_opacity * 2.55))),
            self,
            "选择边框颜色",
            QColorDialog.ColorDialogOption.ShowAlphaChannel,
        )
        if color.isValid():
            self.current_border_color = (color.red(), color.green(), color.blue())
            self.current_border_opacity = int(round(color.alpha() / 255 * 100))
            self.slider_border_opacity.setValue(self.current_border_opacity)
            self._update_color_button(self.btn_color, self.current_border_color, self.current_border_opacity)
            self.check_auto_palette.setChecked(False)
            if not self.text_color_overridden or self.current_text_color == self.current_auto_text_color:
                self.current_auto_text_color = self._get_default_text_color_for_style()
                self.current_text_color = self.current_auto_text_color
                self._update_color_button(self.btn_text_color, self.current_text_color)
            self.update_preview()

    def choose_text_color(self):
        color = QColorDialog.getColor(QColor(*self.current_text_color), self, "选择文字颜色")
        if color.isValid():
            self.current_text_color = (color.red(), color.green(), color.blue())
            self.text_color_overridden = True
            self._update_color_button(self.btn_text_color, self.current_text_color)
            self.update_preview()

    def reset_text_offsets(self):
        self.slider_offset_x.setValue(0)
        self.slider_offset_y.setValue(0)
        self.update_preview()

    def get_config(self):
        return {
            "style_preset": self.combo_style_preset.currentData(),
            "filter": self.combo_filter.currentData(),
            "border_style": self.combo_border.currentData(),
            "border_color": self.current_border_color,
            "border_opacity": self.current_border_opacity,
            "border_scale": self.slider_border_scale.value(),
            "border_ratio": self.slider_border_ratio.value(),
            "text_gap": self.slider_text_gap.value(),
            "blurfill_corner_radius": self.slider_blurfill_radius.value(),
            "auto_palette_candidate": self.combo_auto_palette_candidate.currentData(),
            "text_color": self.current_text_color,
            "show_exif": self.check_exif.isChecked(),
            "exif_fields": self.get_selected_exif_fields(),
            "manual_exif": self.get_manual_exif_values(),
            "portrait_text_layout": self.combo_portrait_layout.currentData(),
            "text_anchor": self.combo_text_anchor.currentData(),
            "text_offset_x": self.slider_offset_x.value(),
            "text_offset_y": self.slider_offset_y.value(),
            "signature_font": self.combo_signature_font.currentData(),
            "signature_text_scale": self.slider_signature_text_scale.value(),
            "signature_image_path": self.signature_image_path,
            "signature_image_scale": self.slider_signature_scale.value(),
            "signature_image_opacity": self.slider_signature_opacity.value(),
            "signature_image_offset_x": self.slider_signature_offset_x.value(),
            "signature_image_offset_y": self.slider_signature_offset_y.value(),
            "exif_font": self.combo_exif_font.currentData(),
            "exif_text_scale": self.slider_exif_text_scale.value(),
            "custom_text": self.input_custom_text.text().strip(),
            "output_format": self.combo_output_format.currentData(),
            "jpeg_quality": self._safe_int(self.input_quality.text(), 95, 30, 100),
            "keep_exif": self.check_keep_exif.isChecked(),
            "max_output_width": self._safe_int(self.input_max_width.text(), 0, 0, 20000),
        }

    def _safe_int(self, value, default, minimum=None, maximum=None):
        try:
            parsed = int(str(value).strip())
        except Exception:
            return default
        if minimum is not None:
            parsed = max(minimum, parsed)
        if maximum is not None:
            parsed = min(maximum, parsed)
        return parsed

    def _get_original_exif_bytes(self, image_path):
        try:
            with Image.open(image_path) as original:
                return original.info.get("exif")
        except Exception:
            return None

    def _display_image(self):
        if not self.processed_pil_image:
            return

        try:
            # 显式传入 bytesPerLine，避免 Qt 按错误步长解释像素内存，
            # 导致横图斜切错位，严重时也会在部分竖图上触发崩溃。
            self._display_pil_image(self.processed_pil_image)
            self.image_label.setCursor(Qt.CursorShape.OpenHandCursor)
        except Exception as error:
            print(f"Display error: {error}")

    def _get_preview_max_size(self):
        target_size = self.image_label.size()
        width = max(target_size.width(), 420)
        height = max(target_size.height(), 360)
        scale = 1.75
        max_edge = 1400
        preview_width = min(int(width * scale), max_edge)
        preview_height = min(int(height * scale), max_edge)
        return (preview_width, preview_height)

    def _render_preview(self, max_size, status_message=None):
        config = self.get_config()
        self.processed_pil_image = self.processor.process_image(
            self.current_image_path,
            config,
            max_size=max_size,
        )
        self._display_image()
        if status_message:
            self.statusBar().showMessage(status_message, 1500)

    def update_preview(self, *_):
        if self.preview_debounce_timer.isActive():
            self.preview_debounce_timer.stop()

        if not self.current_image_path:
            return

        try:
            self._render_preview(
                self._get_preview_max_size(),
                status_message="预览已更新",
            )
        except Exception as error:
            self.image_label.setPixmap(QPixmap())
            self.image_label.setText(f"预览失败：{error}")
            self.image_label.setCursor(Qt.CursorShape.ArrowCursor)
            self.statusBar().showMessage(f"预览失败：{error}", 4000)
            print(error)

    def resizeEvent(self, event):
        try:
            self._display_image()
        except Exception as error:
            print(f"Resize error: {error}")
        super().resizeEvent(event)

    def save_image(self):
        if not self.current_image_path:
            return

        config = self.get_config()
        default_ext = ".png" if config["output_format"] == "png" else ".jpg"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存图片",
            f"watermarked_image{default_ext}",
            "JPEG Images (*.jpg);;PNG Images (*.png)",
        )
        if not file_path:
            return

        try:
            self.statusBar().showMessage("正在处理全尺寸图片，请稍候...", 0)
            QApplication.processEvents()

            full_img = self.processor.process_image(self.current_image_path, config)
            if config["max_output_width"] and max(full_img.size) > config["max_output_width"]:
                ratio = config["max_output_width"] / max(full_img.size)
                full_img = full_img.resize(
                    (int(full_img.size[0] * ratio), int(full_img.size[1] * ratio)),
                    Image.Resampling.LANCZOS,
                )

            save_kwargs = {}
            if config["output_format"] == "jpeg":
                save_kwargs["quality"] = config["jpeg_quality"]
                save_kwargs["format"] = "JPEG"
                if config["keep_exif"]:
                    exif_bytes = self._get_original_exif_bytes(self.current_image_path)
                    if exif_bytes:
                        save_kwargs["exif"] = exif_bytes
            else:
                save_kwargs["format"] = "PNG"

            full_img.save(file_path, **save_kwargs)
            self.statusBar().showMessage(f"已保存到: {file_path}", 4000)
            QMessageBox.information(self, "导出成功", f"图片已保存到：\n{file_path}")
        except MemoryError:
            QMessageBox.critical(
                self,
                "内存不足",
                "图片分辨率过大，保存时内存不足。\n请关闭其他程序后重试，或先处理较小尺寸的图片。",
            )
            self.statusBar().showMessage("保存失败：内存不足", 5000)
        except Exception as error:
            QMessageBox.critical(self, "处理失败", f"保存时发生错误：\n{error}")
            self.statusBar().showMessage(f"保存失败：{error}", 5000)
            print(f"Save error: {error}")

    def batch_export(self):
        source_dir = QFileDialog.getExistingDirectory(self, "选择批量导出图片文件夹")
        if not source_dir:
            return
        output_dir = QFileDialog.getExistingDirectory(self, "选择导出目录")
        if not output_dir:
            return

        patterns = (".jpg", ".jpeg", ".png", ".webp")
        files = [
            os.path.join(source_dir, name)
            for name in os.listdir(source_dir)
            if name.lower().endswith(patterns)
        ]
        if not files:
            QMessageBox.information(self, "没有图片", "所选目录下没有支持的图片文件。")
            return

        config = self.get_config()
        success = 0
        errors = []
        for image_path in files:
            try:
                full_img = self.processor.process_image(image_path, config)
                if config["max_output_width"] and max(full_img.size) > config["max_output_width"]:
                    ratio = config["max_output_width"] / max(full_img.size)
                    full_img = full_img.resize(
                        (int(full_img.size[0] * ratio), int(full_img.size[1] * ratio)),
                        Image.Resampling.LANCZOS,
                    )
                ext = ".png" if config["output_format"] == "png" else ".jpg"
                target_path = os.path.join(
                    output_dir,
                    f"{os.path.splitext(os.path.basename(image_path))[0]}-watermark{ext}",
                )
                save_kwargs = {"format": "PNG"} if config["output_format"] == "png" else {
                    "format": "JPEG",
                    "quality": config["jpeg_quality"],
                }
                if config["output_format"] == "jpeg" and config["keep_exif"]:
                    exif_bytes = self._get_original_exif_bytes(image_path)
                    if exif_bytes:
                        save_kwargs["exif"] = exif_bytes
                full_img.save(target_path, **save_kwargs)
                success += 1
            except Exception as error:
                errors.append(f"{os.path.basename(image_path)}: {error}")

        summary = f"成功导出 {success} 张。"
        if errors:
            summary += "\n\n失败项目：\n" + "\n".join(errors[:8])
        QMessageBox.information(self, "批量导出完成", summary)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    font = QFont("Segoe UI", 9)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
