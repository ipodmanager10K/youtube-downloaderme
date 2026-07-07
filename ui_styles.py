# ui_styles.py
# MK YouTube Downloader용 모던 다크 테마 QSS 스타일시트

DARK_STYLE = """
/* 전역 스킨 스타일링 */
QMainWindow {
    background-color: #1e1e2e;
}

QWidget {
    color: #cdd6f4;
    font-family: "Malgun Gothic", "Segoe UI", sans-serif;
    font-size: 13px;
}

/* 입력 필드 (LineEdit) */
QLineEdit {
    background-color: #252538;
    border: 2px solid #313244;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #f5e0dc;
    selection-background-color: #cba6f7;
}

QLineEdit:focus {
    border: 2px solid #cba6f7;
}

QLineEdit:disabled {
    background-color: #181825;
    color: #585b70;
}

/* 콤보박스 (ComboBox) */
QComboBox {
    background-color: #252538;
    border: 2px solid #313244;
    border-radius: 8px;
    padding: 6px 12px;
    min-width: 120px;
    color: #cdd6f4;
}

QComboBox:hover {
    border-color: #89b4fa;
}

QComboBox:focus {
    border-color: #cba6f7;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border-left-width: 0px;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}

QComboBox QAbstractItemView {
    background-color: #1e1e2e;
    border: 2px solid #313244;
    selection-background-color: #cba6f7;
    selection-color: #11111b;
    outline: 0px;
}

/* 버튼 스타일링 */
QPushButton {
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 #89b4fa, stop:1 #cba6f7);
    color: #11111b;
    border: none;
    border-radius: 8px;
    padding: 10px 16px;
    font-weight: bold;
    font-size: 13px;
}

QPushButton:hover {
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1, stop:0 #b4befe, stop:1 #f5c2e7);
}

QPushButton:pressed {
    background: #a6adc8;
}

QPushButton:disabled {
    background: #313244;
    color: #585b70;
}

/* 보조 버튼 스타일 (회색/어두운 버튼) */
QPushButton#sub_btn {
    background: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
}

QPushButton#sub_btn:hover {
    background: #45475a;
    border-color: #585b70;
}

QPushButton#sub_btn:pressed {
    background: #181825;
}

/* 닫기/취소 등 경고성 버튼 */
QPushButton#cancel_btn {
    background: #f38ba8;
    color: #11111b;
}

QPushButton#cancel_btn:hover {
    background: #f9e2af;
}

/* 리스트 위젯 (대기열 목록) */
QListWidget {
    background-color: #181825;
    border: 2px solid #313244;
    border-radius: 8px;
    padding: 5px;
}

QListWidget::item {
    background-color: #252538;
    border: 1px solid #313244;
    border-radius: 6px;
    margin: 5px;
    padding: 10px;
}

QListWidget::item:hover {
    border-color: #89b4fa;
}

QListWidget::item:selected {
    border-color: #cba6f7;
    background-color: #313244;
}

/* 프로그레스바 */
QProgressBar {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 6px;
    text-align: center;
    color: #cdd6f4;
    font-weight: bold;
    height: 16px;
}

QProgressBar::chunk {
    background-color: #cba6f7;
    border-radius: 5px;
}

/* 스크롤바 커스텀 */
QScrollBar:vertical {
    border: none;
    background: #1e1e2e;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #45475a;
    min-height: 20px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #585b70;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}

/* 그룹 박스 */
QGroupBox {
    border: 2px solid #313244;
    border-radius: 8px;
    margin-top: 15px;
    padding-top: 15px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #cba6f7;
}

/* 라벨 스타일링 */
QLabel#title_label {
    font-size: 20px;
    font-weight: bold;
    color: #cba6f7;
}

QLabel#desc_label {
    font-size: 12px;
    color: #a6adc8;
}

QLabel#status_label {
    font-size: 12px;
    color: #f9e2af;
}
"""
