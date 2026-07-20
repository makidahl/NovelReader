import pyttsx3
from PyQt5.QtCore import QObject, pyqtSignal

class AudioPlayer(QObject):
    """音频播放器类，封装音量控制和播放功能"""
    
    # 静音状态改变信号
    mute_state_changed = pyqtSignal(bool)
    
    def __init__(self):
        super().__init__()
        
        # 音量设置
        self._volume = 1.0
        self._is_muted = False
        self._original_volume = 1.0
        
        # 语音引擎（可选，根据需要初始化）
        self._engine = None
    
    @property
    def volume(self):
        """获取当前音量（0.0 - 1.0）"""
        return self._volume
    
    @volume.setter
    def volume(self, value):
        """设置音量（0.0 - 1.0）"""
        # 确保音量在有效范围内
        if value < 0.0:
            self._volume = 0.0
        elif value > 1.0:
            self._volume = 1.0
        else:
            self._volume = value
        
        # 如果引擎已初始化，同步更新引擎音量
        if self._engine:
            self._engine.setProperty('volume', self._volume)
    
    @property
    def is_muted(self):
        """获取静音状态"""
        return self._is_muted
    
    def toggle_mute(self):
        """切换静音状态"""
        self._is_muted = not self._is_muted
        
        if self._is_muted:
            # 静音：保存当前音量并设置为0
            self._original_volume = self._volume
            self._volume = 0.0
        else:
            # 取消静音：恢复原始音量
            self._volume = self._original_volume
        
        # 如果引擎已初始化，同步更新引擎音量
        if self._engine:
            self._engine.setProperty('volume', self._volume)
        
        # 发出信号通知状态改变
        self.mute_state_changed.emit(self._is_muted)
    
    def initialize_engine(self, driver_name='sapi5'):
        """初始化语音引擎"""
        try:
            self._engine = pyttsx3.init(driverName=driver_name)
            # 设置初始音量
            self._engine.setProperty('volume', self._volume)
            return True
        except Exception as e:
            print(f"初始化语音引擎失败: {str(e)}")
            return False
    
    def get_available_voices(self):
        """获取所有可用的语音列表"""
        if not self._engine:
            self.initialize_engine()
        
        if self._engine:
            return self._engine.getProperty('voices')
        return []
    
    def set_voice(self, voice_id):
        """设置语音"""
        if self._engine:
            self._engine.setProperty('voice', voice_id)
    
    def set_rate(self, rate):
        """设置语速"""
        if self._engine:
            self._engine.setProperty('rate', rate)
    
    def say(self, text):
        """添加待朗读文本"""
        if self._engine:
            self._engine.say(text)
    
    def run_and_wait(self):
        """执行朗读并等待完成"""
        if self._engine:
            self._engine.runAndWait()
    
    def stop(self):
        """停止当前朗读"""
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass
    
    def shutdown(self):
        """关闭引擎并释放资源"""
        if self._engine:
            try:
                self._engine.stop()
                del self._engine
            except Exception:
                pass
            self._engine = None