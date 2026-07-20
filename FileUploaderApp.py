# 修改导入部分，添加 AudioPlayer
from PyQt5.QtWidgets import (QMainWindow, QPushButton,
                             QTextEdit, QFileDialog, QHBoxLayout, QWidget, QSplitter, QVBoxLayout, QLabel)
from PyQt5.QtGui import QTextCursor, QTextCharFormat, QColor, QMouseEvent
from PyQt5.QtCore import QTimer, Qt
from SpeechThread import SpeechThread
from AudioPlayer import AudioPlayer  # 新增导入

class FileUploaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TextReader")
        self.setGeometry(100, 100, 800, 600)

        # 朗读状态 - 按句朗读
        self.is_playing = False
        self.current_sentence_index = 0  # 句子索引
        self.sentences = []  # 句子列表
        self.sentence_positions = []  # 句子位置
        self.speech_thread = None

        # 存储语速设置
        self.rate = 150
        
        # 使用 AudioPlayer 类管理音频
        self.audio_player = AudioPlayer()  # 新增：创建 AudioPlayer 实例
        # 连接静音状态改变信号
        self.audio_player.mute_state_changed.connect(self.on_mute_state_changed)

        # 高亮格式（当前朗读内容）- 蓝色文字
        self.highlight_format = QTextCharFormat()
        self.highlight_format.setForeground(QColor(Qt.blue))

        # 默认格式（恢复原色）
        self.default_format = QTextCharFormat()
        self.default_format.setForeground(QColor(Qt.black))

        # 创建UI
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QHBoxLayout(central_widget)

        splitter = QSplitter()
        layout.addWidget(splitter)

        # 文本编辑区域（包含进度显示）
        text_container = QWidget()
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 0, 0, 0)
        
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setText("请点击右侧按钮上传文本文件，或拖拽文件至此处...")
        # 启用鼠标点击事件
        self.text_edit.mousePressEvent = self.on_text_clicked
        # 启用拖拽功能
        self.text_edit.setAcceptDrops(True)
        self.text_edit.dragEnterEvent = self.on_drag_enter
        self.text_edit.dragMoveEvent = self.on_drag_move
        self.text_edit.dragLeaveEvent = self.on_drag_leave  # 新增
        self.text_edit.dropEvent = self.on_drop
        text_layout.addWidget(self.text_edit)

        # "从本句开始阅读"按钮 - 初始隐藏
        self.read_from_here_btn = QPushButton("从本句开始阅读")
        self.read_from_here_btn.setFixedSize(120, 30)
        self.read_from_here_btn.clicked.connect(self.start_reading_from_clicked_sentence)
        self.read_from_here_btn.hide()
        text_layout.addWidget(self.read_from_here_btn)

        # 进度标签 - 右下角显示
        self.progress_label = QLabel("")
        self.progress_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.progress_label.setStyleSheet("color: gray; font-size: 12px;")
        text_layout.addWidget(self.progress_label)
        
        splitter.addWidget(text_container)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        self.upload_btn = QPushButton("上传文本文件")
        self.upload_btn.setFixedSize(120, 40)
        self.upload_btn.clicked.connect(self.upload_file)
        right_layout.addWidget(self.upload_btn)

        self.play_btn = QPushButton("播放")
        self.play_btn.setFixedSize(120, 40)
        self.play_btn.clicked.connect(self.toggle_play)
        self.play_btn.setEnabled(False)
        right_layout.addWidget(self.play_btn)

        # 新增：静音按钮
        self.mute_btn = QPushButton("静音")
        self.mute_btn.setFixedSize(120, 30)
        self.mute_btn.clicked.connect(self.toggle_mute)
        right_layout.addWidget(self.mute_btn)

        right_layout.addStretch()
        splitter.addWidget(right_widget)
        splitter.setSizes([640, 160])

        # 记录点击的句子索引
        self.clicked_sentence_index = -1

    def clear_highlight(self):
        """清除文本高亮"""
        cursor = self.text_edit.textCursor()
        cursor.select(QTextCursor.Document)
        cursor.setCharFormat(self.default_format)
        cursor.clearSelection()
        self.text_edit.setTextCursor(cursor)

    def update_progress(self):
        """进度显示"""
        total = len(self.sentences)
        if total > 0:
            current = self.current_sentence_index + 1
            percentage = int((current / total) * 100)
            self.progress_label.setText(f"阅读进度: {current}/{total} ({percentage}%)")
        else:
            self.progress_label.setText("")

    def on_drag_enter(self, event):
        """处理拖拽进入事件 - 添加异常处理"""
        try:
            if event.mimeData().hasUrls():
                for url in event.mimeData().urls():
                    try:
                        file_path = url.toLocalFile()
                        if file_path and file_path.endswith('.txt'):
                            event.acceptProposedAction()
                            self.text_edit.setStyleSheet("background-color: #e8f4f8; border: 2px dashed #4a90d9;")
                            return
                    except Exception:
                        continue
                event.ignore()
        except Exception:
            event.ignore()

    def on_drag_move(self, event):
        """处理拖拽移动事件"""
        try:
            if event.mimeData().hasUrls():
                event.acceptProposedAction()
        except Exception:
            event.ignore()

    def on_drag_leave(self, event):
        """处理拖拽离开事件"""
        try:
            self.text_edit.setStyleSheet("")
            event.accept()
        except Exception:
            event.ignore()

    def on_drop(self, event):
        """处理文件放下事件 - 添加文件存在性检查和异常处理"""
        try:
            if not event.mimeData().hasUrls():
                event.ignore()
                return
            
            self.text_edit.setStyleSheet("")
            
            file_path = None
            for url in event.mimeData().urls():
                try:
                    local_path = url.toLocalFile()
                    if local_path and local_path.endswith('.txt'):
                        import os
                        if os.path.exists(local_path) and os.path.isfile(local_path):
                            file_path = local_path
                            break
                except Exception:
                    continue
            
            if not file_path:
                self.text_edit.setText("请拖拽有效的文本文件（.txt格式）")
                event.ignore()
                return
            
            if self.sentences:
                from PyQt5.QtWidgets import QMessageBox
                reply = QMessageBox.question(self, '确认覆盖', 
                                            '当前已有内容，确定要覆盖吗？',
                                            QMessageBox.Yes | QMessageBox.No, 
                                            QMessageBox.No)
                if reply == QMessageBox.No:
                    event.ignore()
                    return
            
            event.acceptProposedAction()
            self.upload_file_from_path(file_path)
        except Exception as e:
            self.text_edit.setText(f"处理文件失败: {str(e)}")
            event.ignore()
    
    def upload_file_from_path(self, file_path):
        """从文件路径读取文本文件 - 添加完整异常处理"""
        import re
        import os
        try:
            # 验证文件路径
            if not file_path or not os.path.exists(file_path):
                self.text_edit.setText("文件不存在")
                return
            
            if not os.path.isfile(file_path):
                self.text_edit.setText("路径不是有效文件")
                return
            
            # 尝试读取文件，支持多种编码
            content = ""
            encodings = ['utf-8', 'gbk', 'gb2312', 'big5']
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            
            if not content:
                self.text_edit.setText("无法读取文件内容")
                return
            
            self.text_edit.setText(content)
            self.sentences = []
            self.sentence_positions = []
            
            pattern = r'([^。！？]+[。！？])'
            matches = re.finditer(pattern, content)
            
            for match in matches:
                sentence = match.group(1).strip()
                if sentence:
                    self.sentences.append(sentence)
                    self.sentence_positions.append(match.start())
            
            if self.sentence_positions:
                last_pos = self.sentence_positions[-1] + len(self.sentences[-1])
            else:
                last_pos = 0
            remaining = content[last_pos:].strip()
            if remaining:
                self.sentences.append(remaining)
                self.sentence_positions.append(last_pos)
            
            self.current_sentence_index = 0
            self.play_btn.setEnabled(True)
            self.clear_highlight()
            self.update_progress()
        except Exception as e:
            self.text_edit.setText(f"读取文件失败: {str(e)}")
            self.clear_highlight()
            self.update_progress()

    def upload_file(self):
        """上传并读取文本文件 - 按句分割"""
        import re
        file_path, _ = QFileDialog.getOpenFileName(self, "选择文本文件", "", "文本文件 (*.txt)")
        if file_path:
            self.upload_file_from_path(file_path)

    def toggle_play(self):
        """切换播放/暂停状态"""
        if not self.sentences:
            return

        if self.is_playing:
            # 暂停播放 - 立即停止当前朗读
            self.is_playing = False
            self.play_btn.setText("播放")
            # 停止当前朗读线程（立即生效）
            if self.speech_thread and self.speech_thread.isRunning():
                self.speech_thread.stop()
                self.speech_thread.wait()
        else:
            # 开始/继续播放 - 从当前位置继续，不重读当前句
            self.play_btn.setText("暂停")
            self.is_playing = True
            self.read_next_sentence()

    def on_mute_state_changed(self, is_muted):
        """静音状态改变的回调"""
        if is_muted:
            self.mute_btn.setText("取消静音")
        else:
            self.mute_btn.setText("静音")

    # 重写：使用 AudioPlayer 的 toggle_mute
    def toggle_mute(self):
        """切换静音状态 - 使用 AudioPlayer 实现"""
        self.audio_player.toggle_mute()

    def read_next_sentence(self):
        """朗读下一句 - 使用 AudioPlayer 的音量设置"""
        if not self.is_playing:
            return

        if self.current_sentence_index >= len(self.sentences):
            # 朗读完毕
            self.is_playing = False
            self.play_btn.setText("播放")
            self.current_sentence_index = 0
            self.clear_highlight()
            self.update_progress()
            return

        # 获取当前句子
        sentence = self.sentences[self.current_sentence_index]

        # 清除之前的高亮，然后高亮当前句子
        self.clear_highlight()
        self.highlight_sentence()
        self.update_progress()

        # 在新线程中进行语音朗读，使用 AudioPlayer 的音量
        self.speech_thread = SpeechThread(sentence, rate=self.rate, volume=self.audio_player.volume)
        self.speech_thread.finished.connect(self.on_sentence_finished)
        self.speech_thread.start()

    def closeEvent(self, event):
        """关闭窗口时停止播放并释放资源"""
        self.is_playing = False
        if self.speech_thread and self.speech_thread.isRunning():
            self.speech_thread.stop()
            self.speech_thread.wait()
        self.audio_player.shutdown()  # 关闭 AudioPlayer
        event.accept()

    def on_text_clicked(self, event: QMouseEvent):
        """处理文本框点击事件"""
        if not self.sentences:
            return
        
        # 获取点击位置对应的文档位置
        cursor = self.text_edit.cursorForPosition(event.pos())
        click_pos = cursor.position()
        
        # 查找点击位置所在的句子
        sentence_index = -1
        for i, pos in enumerate(self.sentence_positions):
            if i < len(self.sentences) - 1:
                next_pos = self.sentence_positions[i + 1]
                if pos <= click_pos < next_pos:
                    sentence_index = i
                    break
            else:
                # 最后一个句子
                sentence_index = i
                break
        
        if sentence_index >= 0:
            self.clicked_sentence_index = sentence_index
            
            # 高亮点击的句子
            self.clear_highlight()
            cursor = self.text_edit.textCursor()
            start_pos = self.sentence_positions[sentence_index]
            sentence = self.sentences[sentence_index]
            cursor.setPosition(start_pos)
            cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, len(sentence))
            cursor.setCharFormat(self.highlight_format)
            self.text_edit.setTextCursor(cursor)
            
            # 显示"从本句开始阅读"按钮
            self.read_from_here_btn.show()

    def start_reading_from_clicked_sentence(self):
        """从点击的句子开始阅读"""
        # 增加边界检查
        if self.clicked_sentence_index < 0 or self.clicked_sentence_index >= len(self.sentences):
            return
        
        if not self.sentences:
            return
        
        # 停止当前朗读（增加异常处理）
        if self.is_playing and self.speech_thread and self.speech_thread.isRunning():
            try:
                # 断开旧线程的 finished 信号连接，防止干扰新的朗读流程
                self.speech_thread.finished.disconnect()
                self.speech_thread.stop()
                self.speech_thread.wait()
            except Exception:
                pass
        
        # 设置当前句子索引为点击的句子
        self.current_sentence_index = self.clicked_sentence_index
        
        # 隐藏按钮
        self.read_from_here_btn.hide()
        
        # 开始播放 - 不需要先设置 is_playing = False
        self.play_btn.setText("暂停")
        self.is_playing = True
        self.read_next_sentence()

    # 新增：静音切换方法
    # 删除以下重复的 toggle_mute 方法（第316-325行），保留第208-210行使用 AudioPlayer 的版本
    # def toggle_mute(self):
    #     """切换静音状态"""
    #     self.is_muted = not self.is_muted
    #     if self.is_muted:
    #         self.original_volume = self.volume
    #         self.volume = 0.0
    #         self.mute_btn.setText("取消静音")
    #     else:
    #         self.volume = self.original_volume
    #         self.mute_btn.setText("静音")

    def highlight_sentence(self):
        """高亮当前句子并自动滚动到中上区域"""
        if self.current_sentence_index < 0 or self.current_sentence_index >= len(self.sentences):
            return
        
        cursor = self.text_edit.textCursor()
        start_pos = self.sentence_positions[self.current_sentence_index]
        sentence = self.sentences[self.current_sentence_index]
        cursor.setPosition(start_pos)
        cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, len(sentence))
        cursor.setCharFormat(self.highlight_format)
        self.text_edit.setTextCursor(cursor)
        
        # 自动滚动到中上区域
        self.ensure_sentence_visible()
    
    def ensure_sentence_visible(self):
        """确保当前句子显示在文本框的中上区域"""
        if self.current_sentence_index < 0 or self.current_sentence_index >= len(self.sentences):
            return
        
        # 获取当前句子的位置
        cursor = self.text_edit.textCursor()
        start_pos = self.sentence_positions[self.current_sentence_index]
        cursor.setPosition(start_pos)
        
        # 获取光标在视图中的矩形位置
        cursor_rect = self.text_edit.cursorRect(cursor)
        
        # 获取文本框的可见区域
        viewport_rect = self.text_edit.viewport().rect()
        
        # 计算目标滚动位置：让句子位于视图的中上区域（约30%-40%高度处）
        target_y = cursor_rect.top() - viewport_rect.height() * 0.35
        
        # 获取垂直滚动条
        scroll_bar = self.text_edit.verticalScrollBar()
        
        # 设置滚动位置（确保不超出范围）
        min_scroll = scroll_bar.minimum()
        max_scroll = scroll_bar.maximum()
        scroll_value = max(min_scroll, min(target_y, max_scroll))
        
        scroll_bar.setValue(int(scroll_value))
    
    def on_sentence_finished(self):
        """句子朗读完成后的回调"""
        if not self.is_playing:
            return
        
        # 移动到下一句
        self.current_sentence_index += 1
        self.read_next_sentence()