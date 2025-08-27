"""
テスト用の共通設定とフィクスチャ
"""

import pytest
import sys
import os

# プロジェクトルートをPythonパスに追加
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models.pomodoro import PomodoroTimer, TimerStatus, SessionType


@pytest.fixture
def client():
    """Flaskテストクライアント"""
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.test_client() as client:
        with app.app_context():
            yield client


@pytest.fixture
def pomodoro_timer():
    """新しいPomodoroTimerインスタンス"""
    return PomodoroTimer()


@pytest.fixture
def mock_time(mocker):
    """時間をモック化するフィクスチャ"""
    return mocker.patch('time.time')


@pytest.fixture
def app_context():
    """Flaskアプリケーションコンテキスト"""
    with app.app_context():
        yield app


class TestHelpers:
    """テスト用のヘルパーメソッド"""
    
    @staticmethod
    def assert_timer_status(status, expected_status, expected_session_type, expected_remaining_time=None):
        """タイマー状態をアサートするヘルパー"""
        assert status['status'] == expected_status
        assert status['session_type'] == expected_session_type
        if expected_remaining_time is not None:
            assert status['remaining_time'] == expected_remaining_time
    
    @staticmethod
    def create_running_timer(timer, elapsed_time=0):
        """実行中のタイマーを作成するヘルパー"""
        import time
        timer.start_time = time.time() - elapsed_time
        timer.status = TimerStatus.RUNNING
        return timer
