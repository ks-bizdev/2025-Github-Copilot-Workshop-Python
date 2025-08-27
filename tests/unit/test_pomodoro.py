"""
PomodoroTimerクラスの単体テスト
"""

import pytest
import time
from unittest.mock import patch, MagicMock

from models.pomodoro import PomodoroTimer, TimerStatus, SessionType
from tests.conftest import TestHelpers


@pytest.mark.unit
class TestPomodoroTimer:
    """PomodoroTimerクラスのテスト"""
    
    def test_initial_state(self, pomodoro_timer):
        """初期状態のテスト"""
        timer = pomodoro_timer
        
        # デフォルト値の確認
        assert timer.work_duration == 25 * 60
        assert timer.short_break_duration == 5 * 60
        assert timer.long_break_duration == 15 * 60
        assert timer.sessions_until_long_break == 4
        assert timer.completed_work_sessions == 0
        
        # 初期状態の確認
        assert timer.status == TimerStatus.STOPPED
        assert timer.current_session_type == SessionType.WORK
        assert timer.remaining_time == timer.work_duration
        assert timer.start_time is None
        assert timer.pause_time is None
    
    def test_start_timer_from_stopped(self, pomodoro_timer, mock_time):
        """停止状態からタイマーを開始するテスト"""
        timer = pomodoro_timer
        mock_time.return_value = 1000.0
        
        timer.start()
        
        assert timer.status == TimerStatus.RUNNING
        assert timer.start_time == 1000.0
        assert timer.pause_time is None
    
    def test_start_timer_from_paused(self, pomodoro_timer, mock_time):
        """一時停止状態からタイマーを再開するテスト"""
        timer = pomodoro_timer
        
        # タイマーを開始して一時停止状態にする
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        with patch('time.time', return_value=1500.0):
            timer.pause()
        
        # 再開時のテスト
        mock_time.return_value = 2000.0
        timer.start()
        
        assert timer.status == TimerStatus.RUNNING
        # 一時停止期間(500秒)が開始時間に加算される
        assert timer.start_time == 1500.0  # 1000 + (2000 - 1500)
        assert timer.pause_time is None
    
    def test_pause_timer(self, pomodoro_timer, mock_time):
        """タイマーの一時停止テスト"""
        timer = pomodoro_timer
        
        # タイマーを開始
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        # 一時停止
        mock_time.return_value = 1300.0
        timer.pause()
        
        assert timer.status == TimerStatus.PAUSED
        assert timer.pause_time == 1300.0
        # 残り時間が更新される（1500 - 300 = 1200）
        assert timer.remaining_time == 1200
    
    def test_pause_non_running_timer(self, pomodoro_timer):
        """実行中でないタイマーの一時停止（何も起こらない）"""
        timer = pomodoro_timer
        original_status = timer.status
        
        timer.pause()
        
        assert timer.status == original_status
        assert timer.pause_time is None
    
    def test_reset_timer(self, pomodoro_timer):
        """タイマーのリセットテスト"""
        timer = pomodoro_timer
        
        # タイマーを開始して状態を変更
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        timer.reset()
        
        assert timer.status == TimerStatus.STOPPED
        assert timer.start_time is None
        assert timer.pause_time is None
        assert timer.remaining_time == timer.work_duration
    
    def test_update_remaining_time_running(self, pomodoro_timer):
        """実行中の残り時間更新テスト"""
        timer = pomodoro_timer
        
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        with patch('time.time', return_value=1300.0):
            timer._update_remaining_time()
        
        # 1500秒 - 300秒経過 = 1200秒残り
        assert timer.remaining_time == 1200
    
    def test_update_remaining_time_not_running(self, pomodoro_timer):
        """停止中の残り時間更新（何も起こらない）"""
        timer = pomodoro_timer
        original_remaining = timer.remaining_time
        
        timer._update_remaining_time()
        
        assert timer.remaining_time == original_remaining
    
    def test_session_duration_work(self, pomodoro_timer):
        """作業セッション時間の取得テスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.WORK
        
        assert timer._get_session_duration() == timer.work_duration
    
    def test_session_duration_short_break(self, pomodoro_timer):
        """短い休憩セッション時間の取得テスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.SHORT_BREAK
        
        assert timer._get_session_duration() == timer.short_break_duration
    
    def test_session_duration_long_break(self, pomodoro_timer):
        """長い休憩セッション時間の取得テスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.LONG_BREAK
        
        assert timer._get_session_duration() == timer.long_break_duration
    
    def test_is_session_complete_true(self, pomodoro_timer):
        """セッション完了判定（完了）のテスト"""
        timer = pomodoro_timer
        
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        # 十分な時間が経過してセッション完了
        with patch('time.time', return_value=2600.0):  # 1600秒経過（1500秒より多い）
            assert timer.is_session_complete() is True
    
    def test_is_session_complete_false(self, pomodoro_timer):
        """セッション完了判定（未完了）のテスト"""
        timer = pomodoro_timer
        
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        # まだセッション継続中
        with patch('time.time', return_value=1300.0):  # 300秒経過
            assert timer.is_session_complete() is False
    
    def test_complete_work_session_to_short_break(self, pomodoro_timer):
        """作業セッション完了後の短い休憩への切り替えテスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.WORK
        timer.completed_work_sessions = 1
        
        timer.complete_session()
        
        assert timer.current_session_type == SessionType.SHORT_BREAK
        assert timer.completed_work_sessions == 2
        assert timer.status == TimerStatus.STOPPED
        assert timer.remaining_time == timer.short_break_duration
    
    def test_complete_work_session_to_long_break(self, pomodoro_timer):
        """4回目の作業セッション完了後の長い休憩への切り替えテスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.WORK
        timer.completed_work_sessions = 3  # 4回目になる
        
        timer.complete_session()
        
        assert timer.current_session_type == SessionType.LONG_BREAK
        assert timer.completed_work_sessions == 4
        assert timer.status == TimerStatus.STOPPED
        assert timer.remaining_time == timer.long_break_duration
    
    def test_complete_break_session_to_work(self, pomodoro_timer):
        """休憩セッション完了後の作業への切り替えテスト"""
        timer = pomodoro_timer
        timer.current_session_type = SessionType.SHORT_BREAK
        
        timer.complete_session()
        
        assert timer.current_session_type == SessionType.WORK
        assert timer.status == TimerStatus.STOPPED
        assert timer.remaining_time == timer.work_duration
    
    def test_get_status_stopped(self, pomodoro_timer):
        """停止状態のステータス取得テスト"""
        timer = pomodoro_timer
        
        status = timer.get_status()
        
        expected_status = {
            'status': 'stopped',
            'session_type': 'work',
            'remaining_time': 1500,
            'total_time': 1500,
            'completed_sessions': 0,
            'is_complete': False
        }
        
        assert status == expected_status
    
    def test_get_status_running(self, pomodoro_timer):
        """実行中状態のステータス取得テスト"""
        timer = pomodoro_timer
        
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        with patch('time.time', return_value=1300.0):
            status = timer.get_status()
        
        expected_status = {
            'status': 'running',
            'session_type': 'work',
            'remaining_time': 1200,  # 1500 - 300
            'total_time': 1500,
            'completed_sessions': 0,
            'is_complete': False
        }
        
        assert status == expected_status
    
    def test_update_settings(self, pomodoro_timer):
        """設定更新のテスト"""
        timer = pomodoro_timer
        
        timer.update_settings(
            work_duration=30,
            short_break_duration=10,
            long_break_duration=20,
            sessions_until_long_break=6
        )
        
        assert timer.work_duration == 30 * 60
        assert timer.short_break_duration == 10 * 60
        assert timer.long_break_duration == 20 * 60
        assert timer.sessions_until_long_break == 6
    
    def test_update_settings_partial(self, pomodoro_timer):
        """部分的な設定更新のテスト"""
        timer = pomodoro_timer
        original_short_break = timer.short_break_duration
        
        timer.update_settings(work_duration=30)
        
        assert timer.work_duration == 30 * 60
        assert timer.short_break_duration == original_short_break  # 変更されない
    
    def test_update_settings_while_stopped_updates_remaining_time(self, pomodoro_timer):
        """停止中の設定更新で残り時間も更新されるテスト"""
        timer = pomodoro_timer
        
        timer.update_settings(work_duration=30)
        
        assert timer.remaining_time == 30 * 60
    
    @pytest.mark.parametrize("session_type,expected_duration", [
        (SessionType.WORK, 25 * 60),
        (SessionType.SHORT_BREAK, 5 * 60),
        (SessionType.LONG_BREAK, 15 * 60),
    ])
    def test_set_session_duration(self, pomodoro_timer, session_type, expected_duration):
        """セッション時間設定のパラメータ化テスト"""
        timer = pomodoro_timer
        timer.current_session_type = session_type
        
        timer._set_session_duration()
        
        assert timer.remaining_time == expected_duration


@pytest.mark.unit
class TestTimerEdgeCases:
    """タイマーのエッジケーステスト"""
    
    def test_remaining_time_never_negative(self, pomodoro_timer):
        """残り時間が負の値にならないテスト"""
        timer = pomodoro_timer
        
        with patch('time.time', return_value=1000.0):
            timer.start()
        
        # セッション時間を大幅に超過
        with patch('time.time', return_value=5000.0):
            timer._update_remaining_time()
        
        assert timer.remaining_time == 0
    
    def test_multiple_session_cycles(self, pomodoro_timer):
        """複数セッションサイクルのテスト"""
        timer = pomodoro_timer
        
        # 4回の作業セッション完了をシミュレート
        for i in range(4):
            timer.current_session_type = SessionType.WORK
            timer.complete_session()
            
            if i < 3:
                # 短い休憩への切り替え確認
                assert timer.current_session_type == SessionType.SHORT_BREAK
                # 休憩完了
                timer.complete_session()
                assert timer.current_session_type == SessionType.WORK
            else:
                # 4回目は長い休憩
                assert timer.current_session_type == SessionType.LONG_BREAK
        
        assert timer.completed_work_sessions == 4
