"""
ポモドーロタイマーのコアロジックを管理するモデルクラス
"""

import time
from datetime import datetime, timedelta
from enum import Enum


class TimerStatus(Enum):
    """タイマーの状態を定義"""
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class SessionType(Enum):
    """セッションの種類を定義"""
    WORK = "work"
    SHORT_BREAK = "short_break"
    LONG_BREAK = "long_break"


class PomodoroTimer:
    """
    ポモドーロテクニックのタイマー機能を提供するクラス
    
    基本的なポモドーロサイクル：
    - 25分の作業セッション
    - 5分の短い休憩
    - 4回の作業セッション後に15分の長い休憩
    """
    
    def __init__(self):
        # デフォルト時間設定（秒）
        self.work_duration = 25 * 60  # 25分
        self.short_break_duration = 5 * 60  # 5分
        self.long_break_duration = 15 * 60  # 15分
        
        # セッション管理
        self.sessions_until_long_break = 4  # 長い休憩までのセッション数
        self.completed_work_sessions = 0  # 完了した作業セッション数
        
        # タイマー状態
        self.status = TimerStatus.STOPPED
        self.current_session_type = SessionType.WORK
        self.remaining_time = self.work_duration
        self.start_time = None
        self.pause_time = None
        
    def start(self):
        """タイマーを開始"""
        if self.status == TimerStatus.STOPPED:
            self.start_time = time.time()
        elif self.status == TimerStatus.PAUSED:
            # 一時停止から再開する場合、一時停止時間分を考慮して開始時間を調整
            if self.pause_time and self.start_time:
                pause_duration = self.pause_time - self.start_time
                self.start_time = time.time() - pause_duration
            
        self.status = TimerStatus.RUNNING
        self.pause_time = None
        
    def pause(self):
        """タイマーを一時停止"""
        if self.status == TimerStatus.RUNNING:
            self.status = TimerStatus.PAUSED
            self.pause_time = time.time()
            self._update_remaining_time()
            
    def reset(self):
        """タイマーをリセット"""
        self.status = TimerStatus.STOPPED
        self.start_time = None
        self.pause_time = None
        self._set_session_duration()
        
    def _update_remaining_time(self):
        """残り時間を更新"""
        if self.start_time:
            if self.status == TimerStatus.RUNNING:
                elapsed = time.time() - self.start_time
                self.remaining_time = max(0, self._get_session_duration() - elapsed)
            elif self.status == TimerStatus.PAUSED and self.pause_time:
                elapsed = self.pause_time - self.start_time
                self.remaining_time = max(0, self._get_session_duration() - elapsed)
            
    def _get_session_duration(self):
        """現在のセッションタイプに応じた時間を取得"""
        if self.current_session_type == SessionType.WORK:
            return self.work_duration
        elif self.current_session_type == SessionType.SHORT_BREAK:
            return self.short_break_duration
        else:  # LONG_BREAK
            return self.long_break_duration
            
    def _set_session_duration(self):
        """現在のセッションタイプに応じて残り時間を設定"""
        self.remaining_time = self._get_session_duration()
        
    def is_session_complete(self):
        """セッションが完了しているかチェック"""
        self._update_remaining_time()
        return self.remaining_time <= 0
        
    def complete_session(self):
        """現在のセッションを完了し、次のセッションに切り替え"""
        if self.current_session_type == SessionType.WORK:
            self.completed_work_sessions += 1
            
            # 4回の作業セッション後は長い休憩
            if self.completed_work_sessions % self.sessions_until_long_break == 0:
                self.current_session_type = SessionType.LONG_BREAK
            else:
                self.current_session_type = SessionType.SHORT_BREAK
        else:
            # 休憩後は作業セッション
            self.current_session_type = SessionType.WORK
            
        self.reset()
        
    def get_status(self):
        """現在の状態を辞書形式で取得"""
        self._update_remaining_time()
        
        return {
            "status": self.status.value,
            "session_type": self.current_session_type.value,
            "remaining_time": int(self.remaining_time),
            "total_time": self._get_session_duration(),
            "completed_sessions": self.completed_work_sessions,
            "is_complete": self.is_session_complete()
        }
        
    def update_settings(self, work_duration=None, short_break_duration=None, 
                       long_break_duration=None, sessions_until_long_break=None):
        """設定を更新"""
        if work_duration:
            self.work_duration = work_duration * 60
        if short_break_duration:
            self.short_break_duration = short_break_duration * 60
        if long_break_duration:
            self.long_break_duration = long_break_duration * 60
        if sessions_until_long_break:
            self.sessions_until_long_break = sessions_until_long_break
            
        # 現在停止中の場合は残り時間も更新
        if self.status == TimerStatus.STOPPED:
            self._set_session_duration()
