# ffmpeg_installer.py
import os
import zipfile
import urllib.request
import shutil
from PySide6.QtCore import QThread, Signal

class FFmpegInstallWorker(QThread):
    # QT 시그널 정의
    progress_updated = Signal(int)     # 다운로드 진행률 (%)
    status_changed = Signal(str)       # 상태 메시지
    finished_success = Signal()        # 설치 성공 시
    finished_error = Signal(str)       # 실패 시 에러 메시지

    def __init__(self, target_dir, parent=None):
        super().__init__(parent)
        self.target_dir = target_dir

    def run(self):
        self.status_changed.emit("FFmpeg 다운로드 서버에 연결하는 중...")
        
        # Gyan.dev의 안정적인 FFmpeg 릴리즈 essentials 빌드 다운로드 URL
        url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
        zip_path = os.path.join(self.target_dir, "ffmpeg_temp.zip")
        
        try:
            # 1. 파일 다운로드 (진행 상황 피드백 제공)
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req) as response:
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0
                block_size = 1024 * 128  # 128KB 블록 단위
                
                with open(zip_path, 'wb') as f:
                    while True:
                        block = response.read(block_size)
                        if not block:
                            break
                        f.write(block)
                        downloaded += len(block)
                        if total_size > 0:
                            percent = int((downloaded / total_size) * 100)
                            self.progress_updated.emit(percent)
                            self.status_changed.emit(
                                f"다운로드 중... {percent}% ({downloaded/(1024*1024):.1f}MB / {total_size/(1024*1024):.1f}MB)"
                            )
            
            # 2. 압축 해제 및 필요한 바이너리만 추출
            self.status_changed.emit("압축 파일 해제 및 설치 중...")
            
            if not os.path.exists(self.target_dir):
                os.makedirs(self.target_dir, exist_ok=True)
                
            extracted_count = 0
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for member in zip_ref.namelist():
                    # ffmpeg.exe와 ffprobe.exe만 타겟 폴더 루트에 직접 추출
                    if member.endswith('ffmpeg.exe') or member.endswith('ffprobe.exe'):
                        filename = os.path.basename(member)
                        target_path = os.path.join(self.target_dir, filename)
                        
                        # 파일 쓰기
                        with zip_ref.open(member) as source, open(target_path, "wb") as target:
                            shutil.copyfileobj(source, target)
                        extracted_count += 1
            
            # 3. 임시 zip 파일 삭제
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except:
                    pass
            
            if extracted_count >= 2:
                self.finished_success.emit()
            else:
                self.finished_error.emit("압축 파일 내에서 ffmpeg.exe 또는 ffprobe.exe를 찾을 수 없습니다.")
                
        except Exception as e:
            # 임시 파일 정리
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except:
                    pass
            self.finished_error.emit(f"설치 중 오류 발생: {str(e)}")
