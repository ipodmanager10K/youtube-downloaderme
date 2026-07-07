import os
import re
import sys
from PySide6.QtCore import QThread, Signal
import yt_dlp

class DownloadCancelledException(Exception):
    """사용자에 의해 다운로드가 취소되었을 때 발생하는 예외"""
    pass

class YTDLPLogger:
    def __init__(self, worker):
        self.worker = worker

    def debug(self, msg):
        # yt-dlp의 디버그 출력 로그를 파싱하여 상태를 GUI에 실시간 반영
        if "[Merger]" in msg or "Merging formats" in msg:
            self.worker.status_changed.emit("비디오와 오디오 병합 중 (FFmpeg)...")
        elif "[ExtractAudio]" in msg or "Extracting audio" in msg:
            self.worker.status_changed.emit("오디오 추출 중...")
        elif "[ffmpeg]" in msg:
            self.worker.status_changed.emit("FFmpeg 미디어 변환 중...")
        elif "[postprocess]" in msg or "Post-processing" in msg:
            self.worker.status_changed.emit("후처리 작업 중...")

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        # 에러 로그는 별도 출력 및 보관 가능
        pass

class YoutubeDownloadWorker(QThread):
    # QT 시그널 정의
    progress_updated = Signal(dict) # {percent: float, speed: str, eta: str, downloaded: str, total: str}
    status_changed = Signal(str)     # 상태 메시지 문자열
    finished_success = Signal(str)  # 성공시 최종 저장된 파일 경로
    finished_error = Signal(str)    # 실패시 에러 메시지
    info_loaded = Signal(dict)       # 동영상 분석 완료 시 제목, 썸네일 등 메타데이터 전달

    def __init__(self, url, output_dir, format_type="video_high", cookie_file=None, parent=None):
        super().__init__(parent)
        self.url = url
        self.output_dir = output_dir
        self.format_type = format_type # "video_high", "video_medium", "audio_only"
        self.cookie_file = cookie_file
        self.is_cancelled = False
        self.title = "분석 중..."
        self._filename = ""

    def run(self):
        self.status_changed.emit("동영상 정보를 분석하는 중...")

        # 다운로드 옵션 설정
        ydl_opts = {
            'outtmpl': os.path.join(self.output_dir, '%(title)s.%(ext)s'),
            'logger': YTDLPLogger(self),
            'progress_hooks': [self._progress_hook],
            'noprogress': True, # 기본 터미널 진행 상황 제거
        }

        # 로컬 폴더에 ffmpeg.exe가 존재할 경우 명시적으로 위치 지정
        app_dir = os.path.dirname(os.path.abspath(__file__))
        if os.path.exists(os.path.join(app_dir, 'ffmpeg.exe')):
            ydl_opts['ffmpeg_location'] = app_dir


        # 쿠키 파일 적용
        if self.cookie_file and os.path.exists(self.cookie_file):
            ydl_opts['cookiefile'] = self.cookie_file

        # 포맷 세팅
        if self.format_type == "video_high":
            # 최고 화질 비디오 + 최고 화질 오디오 (FFmpeg로 자동 병합)
            ydl_opts['format'] = 'bestvideo+bestaudio/best'
        elif self.format_type == "video_medium":
            # 1080p 이하의 비디오 중 최고 화질 + 오디오
            ydl_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
        elif self.format_type == "audio_only":
            # 오디오만 다운로드 후 MP3 변환
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',
            }]

        try:
            # 1. 정보 분석 및 추출
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info_dict = ydl.extract_info(self.url, download=False)
                    self.title = info_dict.get('title', '알 수 없는 동영상')
                    thumbnail = info_dict.get('thumbnail', '')
                    duration = info_dict.get('duration', 0)
                    uploader = info_dict.get('uploader', '알 수 없는 업로더')
                    
                    self.info_loaded.emit({
                        'title': self.title,
                        'thumbnail': thumbnail,
                        'duration': duration,
                        'uploader': uploader
                    })
                except Exception as e:
                    self.finished_error.emit(f"정보 분석 실패: {str(e)}")
                    return

                # 2. 취소 여부 체크
                if self.is_cancelled:
                    self.status_changed.emit("다운로드가 취소되었습니다.")
                    self.finished_error.emit("취소됨")
                    return

                # 3. 실제 다운로드 시작
                self.status_changed.emit("다운로드 시작 중...")
                ydl.download([self.url])

            if self.is_cancelled:
                self.status_changed.emit("다운로드가 취소되었습니다.")
                self.finished_error.emit("취소됨")
            else:
                self.status_changed.emit("완료됨")
                self.finished_success.emit(self.title)

        except DownloadCancelledException:
            self.status_changed.emit("다운로드가 취소되었습니다.")
            self.finished_error.emit("취소됨")
        except Exception as e:
            # 에러 발생 시 처리
            err_msg = str(e)
            if "ffmpeg" in err_msg.lower():
                err_msg = "FFmpeg 에러: 시스템에 FFmpeg가 설치되어 있지 않거나 경로가 잘못되었습니다. 1080p 이상 고화질 및 MP3 변환을 위해 FFmpeg가 필요합니다."
            self.status_changed.emit("오류 발생")
            self.finished_error.emit(err_msg)

    def cancel(self):
        """다운로드 작업을 안전하게 취소하기 위한 메소드"""
        self.is_cancelled = True
        self.status_changed.emit("취소 중...")

    def _progress_hook(self, d):
        # 취소 요청 감지 시 커스텀 예외 발생시켜 yt-dlp 중단
        if self.is_cancelled:
            raise DownloadCancelledException("User requested cancel")

        status = d.get('status')
        if status == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded_bytes = d.get('downloaded_bytes') or 0
            
            percent = 0.0
            if total_bytes > 0:
                percent = (downloaded_bytes / total_bytes) * 100

            # 속도 포맷팅
            speed = d.get('speed')
            speed_str = "0 KB/s"
            if speed:
                if speed > 1024 * 1024:
                    speed_str = f"{speed / (1024 * 1024):.1f} MB/s"
                else:
                    speed_str = f"{speed / 1024:.1f} KB/s"

            # 남은 시간 포맷팅
            eta = d.get('eta')
            eta_str = "00:00"
            if eta:
                mins, secs = divmod(eta, 60)
                hours, mins = divmod(mins, 60)
                if hours > 0:
                    eta_str = f"{hours:02d}:{mins:02d}:{secs:02d}"
                else:
                    eta_str = f"{mins:02d}:{secs:02d}"

            # 다운로드된 양 / 전체 용량
            def format_size(bytes_val):
                if bytes_val is None or bytes_val == 0:
                    return "크기 알 수 없음"
                if bytes_val > 1024 * 1024 * 1024:
                    return f"{bytes_val / (1024 * 1024 * 1024):.1f} GB"
                return f"{bytes_val / (1024 * 1024):.1f} MB"

            downloaded_str = format_size(downloaded_bytes)
            total_str = format_size(total_bytes)

            # GUI에 진행 상황 발송
            self.progress_updated.emit({
                'percent': percent,
                'speed': speed_str,
                'eta': eta_str,
                'downloaded': downloaded_str,
                'total': total_str
            })
            self.status_changed.emit(f"다운로드 중... ({percent:.1f}%)")
            
        elif status == 'finished':
            self.status_changed.emit("다운로드 완료, 파일 처리 중...")
