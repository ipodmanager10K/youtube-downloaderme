import os
import sys
import shutil
import webbrowser
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QComboBox, QListWidget, QListWidgetItem,
    QLabel, QProgressBar, QFileDialog, QCheckBox, QGroupBox, QMessageBox
)
from PySide6.QtGui import QPixmap, QIcon, QGuiApplication
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from downloader import YoutubeDownloadWorker
from ui_styles import DARK_STYLE
from ffmpeg_installer import FFmpegInstallWorker


class TaskItemWidget(QWidget):
    def __init__(self, worker, parent_list_widget, parent_item, parent_window, parent=None):
        super().__init__(parent)
        self.worker = worker
        self.parent_list_widget = parent_list_widget
        self.parent_item = parent_item
        self.parent_window = parent_window
        self.save_dir = worker.output_dir
        self.is_completed = False
        
        self.network_manager = QNetworkAccessManager(self)
        self.network_manager.finished.connect(self.on_thumbnail_loaded)
        
        self.init_ui()
        self.setup_connections()

    def init_ui(self):
        # 메인 레이아웃 (가로 배열)
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        # 1. 썸네일 이미지 영역
        self.thumb_label = QLabel(self)
        self.thumb_label.setFixedSize(120, 68)
        self.thumb_label.setStyleSheet("background-color: #181825; border-radius: 4px; border: 1px solid #313244;")
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setText("썸네일")
        main_layout.addWidget(self.thumb_label)

        # 2. 정보 및 진행 상태 영역 (세로 배열)
        info_layout = QVBoxLayout()
        info_layout.setSpacing(5)

        # 제목 라벨
        self.title_label = QLabel(self.worker.url, self)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #cdd6f4;")
        self.title_label.setWordWrap(False)
        # 긴 제목 생략 처리
        self.title_label.setText(self.elide_text(self.worker.url, 45))
        info_layout.addWidget(self.title_label)

        # 프로그레스 바
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        info_layout.addWidget(self.progress_bar)

        # 세부 정보 상태 라벨 (가로 배열)
        details_layout = QHBoxLayout()
        
        self.status_label = QLabel("준비 중...", self)
        self.status_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.status_label)
        
        details_layout.addStretch()
        
        self.size_label = QLabel("0 MB / 0 MB", self)
        self.size_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
        details_layout.addWidget(self.size_label)
        
        info_layout.addLayout(details_layout)
        main_layout.addLayout(info_layout, stretch=1)

        # 3. 제어 버튼 영역
        self.action_btn = QPushButton("취소", self)
        self.action_btn.setObjectName("cancel_btn")
        self.action_btn.setFixedWidth(80)
        self.action_btn.clicked.connect(self.on_action_clicked)
        main_layout.addWidget(self.action_btn)

    def setup_connections(self):
        self.worker.info_loaded.connect(self.on_info_loaded)
        self.worker.progress_updated.connect(self.on_progress_updated)
        self.worker.status_changed.connect(self.on_status_changed)
        self.worker.finished_success.connect(self.on_finished_success)
        self.worker.finished_error.connect(self.on_finished_error)

    def elide_text(self, text, max_len):
        if len(text) > max_len:
            return text[:max_len] + "..."
        return text

    @Slot(dict)
    def on_info_loaded(self, info):
        title = info.get('title', '알 수 없는 영상')
        self.title_label.setText(self.elide_text(title, 40))
        self.title_label.setToolTip(title)
        
        # 썸네일 다운로드 요청
        thumb_url = info.get('thumbnail')
        if thumb_url:
            self.network_manager.get(QNetworkRequest(QUrl(thumb_url)))

    def on_thumbnail_loaded(self, reply):
        if reply.error() == QNetworkReply.NoError:
            data = reply.readAll()
            pixmap = QPixmap()
            if pixmap.loadFromData(data):
                self.thumb_label.setPixmap(pixmap.scaled(120, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.thumb_label.setText("")
        reply.deleteLater()

    @Slot(dict)
    def on_progress_updated(self, progress):
        self.progress_bar.setValue(int(progress['percent']))
        
        speed = progress['speed']
        eta = progress['eta']
        self.status_label.setText(f"속도: {speed} | 남은 시간: {eta}")
        
        downloaded = progress['downloaded']
        total = progress['total']
        self.size_label.setText(f"{downloaded} / {total}")

    @Slot(str)
    def on_status_changed(self, status):
        self.status_label.setText(status)

    @Slot(str)
    def on_finished_success(self, title):
        self.is_completed = True
        self.progress_bar.setValue(100)
        self.progress_bar.setStyleSheet("QProgressBar::chunk { background-color: #a6e3a1; }") # 초록색 완료 표시
        self.status_label.setText("다운로드 완료!")
        self.action_btn.setText("폴더 열기")
        self.action_btn.setObjectName("sub_btn")
        # 스타일 리프레시
        self.action_btn.style().unpolish(self.action_btn)
        self.action_btn.style().polish(self.action_btn)

    @Slot(str)
    def on_finished_error(self, err_msg):
        if err_msg == "취소됨":
            self.status_label.setText("사용자가 작업을 취소했습니다.")
        else:
            self.status_label.setText(f"에러: {err_msg}")
            self.status_label.setToolTip(err_msg)
            
        self.progress_bar.setStyleSheet("QProgressBar::chunk { background-color: #f38ba8; }") # 빨간색 에러 표시
        self.action_btn.setText("삭제")
        self.action_btn.setObjectName("sub_btn")
        # 스타일 리프레시
        self.action_btn.style().unpolish(self.action_btn)
        self.action_btn.style().polish(self.action_btn)

    def on_action_clicked(self):
        if self.action_btn.text() == "취소":
            reply = QMessageBox.question(
                self, "다운로드 취소", "이 작업을 취소하시겠습니까?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.worker.cancel()
        elif self.action_btn.text() == "폴더 열기":
            if os.path.exists(self.save_dir):
                os.startfile(self.save_dir)
            else:
                QMessageBox.warning(self, "오류", "폴더가 존재하지 않거나 액세스할 수 없습니다.")
        elif self.action_btn.text() == "삭제":
            # 대기열 리스트에서 항목 제거
            row = self.parent_list_widget.row(self.parent_item)
            self.parent_list_widget.takeItem(row)
            self.parent_window.active_workers.discard(self.worker)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MK YouTube Downloader - 한국어 버전")
        self.setMinimumSize(750, 600)
        self.setStyleSheet(DARK_STYLE)
        
        # 활성 다운로드 작업 목록
        self.active_workers = set()
        self.last_clipboard_text = ""

        self.init_ui()
        self.check_ffmpeg()
        self.setup_clipboard()

    def init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # 1. 상단 타이틀 영역
        title_box = QHBoxLayout()
        self.title_label = QLabel("MK YouTube Downloader", self)
        self.title_label.setObjectName("title_label")
        title_box.addWidget(self.title_label)
        
        title_box.addStretch()
        
        self.ffmpeg_status_label = QLabel("", self)
        self.ffmpeg_status_label.setStyleSheet("color: #f9e2af; font-weight: bold; font-size: 11px;")
        title_box.addWidget(self.ffmpeg_status_label)
        
        self.ffmpeg_install_btn = QPushButton("FFmpeg 자동 설치", self)
        self.ffmpeg_install_btn.setObjectName("sub_btn")
        self.ffmpeg_install_btn.setToolTip("클릭하면 1080p 고화질 및 MP3 변환에 필요한 FFmpeg를 자동으로 다운로드하여 설치합니다.")
        self.ffmpeg_install_btn.clicked.connect(self.on_install_ffmpeg)
        self.ffmpeg_install_btn.hide() # 기본적으로 숨김
        title_box.addWidget(self.ffmpeg_install_btn)

        
        main_layout.addLayout(title_box)

        # 2. URL 입력 그룹
        input_group = QGroupBox("다운로드 주소 추가", self)
        input_layout = QHBoxLayout(input_group)
        input_layout.setContentsMargins(15, 15, 15, 15)
        
        self.url_input = QLineEdit(self)
        self.url_input.setPlaceholderText("여기에 유튜브 동영상 또는 재생목록 주소를 입력하세요 (Ctrl+V)")
        input_layout.addWidget(self.url_input)
        
        self.add_btn = QPushButton("대기열 추가", self)
        self.add_btn.clicked.connect(self.on_add_task)
        input_layout.addWidget(self.add_btn)
        
        main_layout.addWidget(input_group)

        # 3. 설정 그룹
        settings_group = QGroupBox("다운로드 설정", self)
        settings_layout = QHBoxLayout(settings_group)
        settings_layout.setContentsMargins(15, 15, 15, 15)
        settings_layout.setSpacing(20)

        # 저장 폴더
        folder_layout = QHBoxLayout()
        folder_label = QLabel("저장 폴더:", self)
        folder_layout.addWidget(folder_label)
        
        self.folder_input = QLineEdit(self)
        default_dir = os.path.join(os.path.expanduser('~'), 'Downloads')
        if not os.path.exists(default_dir):
            default_dir = os.getcwd()
        self.folder_input.setText(default_dir)
        folder_layout.addWidget(self.folder_input)
        
        self.folder_btn = QPushButton("경로 선택", self)
        self.folder_btn.setObjectName("sub_btn")
        self.folder_btn.clicked.connect(self.on_select_folder)
        folder_layout.addWidget(self.folder_btn)
        
        settings_layout.addLayout(folder_layout, stretch=3)

        # 다운로드 포맷
        format_layout = QHBoxLayout()
        format_label = QLabel("품질/포맷:", self)
        format_layout.addWidget(format_label)
        
        self.format_combo = QComboBox(self)
        self.format_combo.addItem("최고 화질 비디오 (MP4/WebM)", "video_high")
        self.format_combo.addItem("일반 1080p 비디오 (MP4)", "video_medium")
        self.format_combo.addItem("초고음질 음원 (MP3 320kbps)", "audio_only")
        format_layout.addWidget(self.format_combo)
        
        settings_layout.addLayout(format_layout, stretch=2)

        main_layout.addWidget(settings_group)

        # 4. 부가 옵션 (클립보드 감시, 쿠키)
        options_layout = QHBoxLayout()
        
        self.clipboard_chk = QCheckBox("클립보드 링크 감시 및 자동 입력", self)
        self.clipboard_chk.setChecked(True)
        options_layout.addWidget(self.clipboard_chk)
        
        options_layout.addStretch()
        
        self.cookie_btn = QPushButton("쿠키(Cookie) 파일 설정", self)
        self.cookie_btn.setObjectName("sub_btn")
        self.cookie_btn.clicked.connect(self.on_select_cookie)
        self.cookie_file_path = None
        options_layout.addWidget(self.cookie_btn)
        
        main_layout.addLayout(options_layout)

        # 5. 대기열 목록 리스트
        queue_group = QGroupBox("다운로드 대기열 및 진행 상태", self)
        queue_layout = QVBoxLayout(queue_group)
        queue_layout.setContentsMargins(10, 15, 10, 10)
        
        self.list_widget = QListWidget(self)
        self.list_widget.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list_widget.setSelectionMode(QListWidget.NoSelection)
        queue_layout.addWidget(self.list_widget)
        
        main_layout.addWidget(queue_group, stretch=1)

    def check_ffmpeg(self):
        """시스템 또는 로컬 앱 폴더에 FFmpeg가 정상적으로 설치되어 있는지 확인"""
        app_dir = os.path.dirname(os.path.abspath(__file__))
        local_ffmpeg_exists = os.path.exists(os.path.join(app_dir, 'ffmpeg.exe'))
        ffmpeg_in_path = shutil.which('ffmpeg') is not None
        
        ffmpeg_found = local_ffmpeg_exists or ffmpeg_in_path
        
        if not ffmpeg_found:
            self.ffmpeg_status_label.setText("⚠️ FFmpeg 없음 (1080p 이상 및 MP3 변환 제한됨)")
            self.ffmpeg_status_label.setStyleSheet("color: #f38ba8; font-weight: bold; font-size: 11px;")
            self.ffmpeg_status_label.setToolTip("고화질 영상 합성과 MP3 변환을 위해 FFmpeg 바이너리를 설치해야 합니다.")
            self.ffmpeg_install_btn.show()
        else:
            self.ffmpeg_status_label.setText("✅ FFmpeg 활성화됨")
            self.ffmpeg_status_label.setStyleSheet("color: #a6e3a1; font-weight: bold; font-size: 11px;")
            self.ffmpeg_status_label.setToolTip("시스템 또는 앱 폴더 내 FFmpeg 바이너리가 감지되었습니다.")
            self.ffmpeg_install_btn.hide()

    def on_install_ffmpeg(self):
        self.ffmpeg_install_btn.setEnabled(False)
        self.ffmpeg_install_btn.setText("설치 중...")
        
        app_dir = os.path.dirname(os.path.abspath(__file__))
        self.ffmpeg_installer_thread = FFmpegInstallWorker(app_dir, self)
        
        def on_progress(percent):
            self.ffmpeg_status_label.setText(f"FFmpeg 설치 중... {percent}%")
            
        def on_status(status):
            self.ffmpeg_status_label.setText(status)
            
        def on_success():
            self.check_ffmpeg()
            QMessageBox.information(
                self, "설치 완료", 
                "FFmpeg 설치가 성공적으로 완료되었습니다!\n이제 고화질 다운로드와 MP3 변환 기능을 사용할 수 있습니다.",
                QMessageBox.Ok
            )
            self.ffmpeg_install_btn.setText("FFmpeg 자동 설치")
            self.ffmpeg_install_btn.setEnabled(True)
            
        def on_error(err_msg):
            self.check_ffmpeg()
            QMessageBox.critical(
                self, "설치 오류", 
                f"FFmpeg 설치 실패: {err_msg}\n\n인터넷 연결을 확인하고 다시 시도해 주세요.",
                QMessageBox.Ok
            )
            self.ffmpeg_install_btn.setText("FFmpeg 자동 설치")
            self.ffmpeg_install_btn.setEnabled(True)
            
        self.ffmpeg_installer_thread.progress_updated.connect(on_progress)
        self.ffmpeg_installer_thread.status_changed.connect(on_status)
        self.ffmpeg_installer_thread.finished_success.connect(on_success)
        self.ffmpeg_installer_thread.finished_error.connect(on_error)
        
        self.ffmpeg_installer_thread.start()


    def setup_clipboard(self):
        """클립보드 데이터 변경 감지 시그널 연결"""
        clipboard = QGuiApplication.clipboard()
        clipboard.dataChanged.connect(self.on_clipboard_changed)

    def on_clipboard_changed(self):
        if not self.clipboard_chk.isChecked():
            return
            
        clipboard = QGuiApplication.clipboard()
        text = clipboard.text().strip()
        
        # 유튜브 주소 양식 검사
        is_youtube = ("youtube.com/watch" in text or 
                      "youtu.be/" in text or 
                      "youtube.com/playlist" in text or 
                      "youtube.com/shorts/" in text)
                      
        if is_youtube and text != self.last_clipboard_text:
            self.last_clipboard_text = text
            self.url_input.setText(text)
            # 메인 윈도우가 최소화되어 있거나 뒤에 있을 때 사용자 알림은 생략하고 입력 필드만 채워 비집적적인 편의성 제공

    def on_select_folder(self):
        selected_dir = QFileDialog.getExistingDirectory(self, "저장할 폴더 선택", self.folder_input.text())
        if selected_dir:
            self.folder_input.setText(selected_dir)

    def on_select_cookie(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "쿠키 텍스트 파일 불러오기 (*.txt)", "", "Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            self.cookie_file_path = file_path
            self.cookie_btn.setText("🍪 쿠키 연동 완료")
            self.cookie_btn.setStyleSheet("background-color: #45475a; color: #a6e3a1;")
        else:
            self.cookie_file_path = None
            self.cookie_btn.setText("쿠키(Cookie) 파일 설정")
            self.cookie_btn.setStyleSheet("")

    def on_add_task(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "입력 오류", "유튜브 주소를 입력해 주세요.")
            return

        save_dir = self.folder_input.text().strip()
        if not os.path.exists(save_dir):
            try:
                os.makedirs(save_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, "저장 폴더 오류", f"폴더 생성 실패: {str(e)}")
                return

        format_type = self.format_combo.currentData()

        # 워커 쓰레드 생성
        worker = YoutubeDownloadWorker(
            url=url,
            output_dir=save_dir,
            format_type=format_type,
            cookie_file=self.cookie_file_path
        )
        self.active_workers.add(worker)

        # 리스트 아이템 UI 추가
        list_item = QListWidgetItem(self.list_widget)
        task_widget = TaskItemWidget(worker, self.list_widget, list_item, self, self)
        list_item.setSizeHint(task_widget.sizeHint())
        
        self.list_widget.addItem(list_item)
        self.list_widget.setItemWidget(list_item, task_widget)

        # 다운로드 쓰레드 실행
        worker.start()

        # 입력 필드 초기화
        self.url_input.clear()

    def closeEvent(self, event):
        """앱 종료 시 진행 중인 다운로드가 있으면 경고"""
        running_tasks = [w for w in self.active_workers if w.isRunning() and not w.is_cancelled]
        if running_tasks:
            reply = QMessageBox.question(
                self, "종료 경고", 
                f"현재 {len(running_tasks)}개의 다운로드가 진행 중입니다.\n종료하시면 다운로드가 중단됩니다. 종료하시겠습니까?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                for w in running_tasks:
                    w.cancel()
                    w.wait() # 쓰레드 안전 종료 대기
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
