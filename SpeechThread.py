import pyttsx3
from PyQt5.QtCore import QThread, pyqtSignal

class SpeechThread(QThread):
    """语音朗读线程，避免阻塞主线程"""
    finished = pyqtSignal()

    def __init__(self, text, rate=150, volume=1.0):
        super().__init__()
        self.text = text
        self.rate = rate
        self.volume = volume
        self._stop_flag = False
        self.engine = None  # 保存引擎引用以便停止

    def stop(self):
        """立即停止朗读"""
        self._stop_flag = True
        # 立即停止引擎（增加异常处理）
        if self.engine:
            try:
                self.engine.stop()
            except Exception:
                pass

    def run(self):
        # 每个线程使用独立的引擎实例
        # 使用 driverName 参数确保使用 SAPI5 驱动，支持动态切换音频设备
        self.engine = pyttsx3.init(driverName='sapi5')
        
        # 获取所有可用的音频输出设备
        voices = self.engine.getProperty('voices')
        
        # 显式设置属性，确保使用当前系统默认设备
        self.engine.setProperty('rate', self.rate)
        
        # 修复：确保音量设置正确生效
        if self.volume < 0.0:
            self.volume = 0.0
        elif self.volume > 1.0:
            self.volume = 1.0
        self.engine.setProperty('volume', self.volume)
        
        # 选择第一个可用声音（通常是系统默认声音）
        if voices:
            self.engine.setProperty('voice', voices[0].id)
        
        self.engine.say(self.text)

        # 朗读并允许中途停止
        self.engine.runAndWait()

        # 清理引擎资源
        self.engine.stop()
        del self.engine
        self.engine = None
        self.finished.emit()