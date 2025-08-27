"""
Flaskアプリケーションの単体テスト
"""

import pytest
import json
from unittest.mock import patch, MagicMock

from app import app, pomodoro_timer
from models.pomodoro import TimerStatus, SessionType


@pytest.mark.unit
class TestFlaskRoutes:
    """Flaskルートのテスト"""
    
    def test_index_route(self, client):
        """メインページのテスト"""
        response = client.get('/')
        
        assert response.status_code == 200
        assert b'pomodoro-timer' in response.data or b'ポモドーロタイマー' in response.data
    
    def test_get_timer_status(self, client):
        """タイマー状態取得APIのテスト"""
        response = client.get('/api/timer/status')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        # 初期状態の確認
        assert data['status'] == 'stopped'
        assert data['session_type'] == 'work'
        assert data['remaining_time'] == 1500
        assert data['total_time'] == 1500
        assert data['completed_sessions'] == 0
        assert data['is_complete'] is False
    
    def test_start_timer(self, client):
        """タイマー開始APIのテスト"""
        # リセットして初期状態にする
        client.post('/api/timer/reset')
        
        response = client.post('/api/timer/start')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'running'
    
    def test_pause_timer(self, client):
        """タイマー一時停止APIのテスト"""
        # まずタイマーを開始
        client.post('/api/timer/start')
        
        response = client.post('/api/timer/pause')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'paused'
    
    def test_reset_timer(self, client):
        """タイマーリセットAPIのテスト"""
        # タイマーを開始してから
        client.post('/api/timer/start')
        
        response = client.post('/api/timer/reset')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'stopped'
        assert data['remaining_time'] == 1500
    
    def test_complete_session(self, client):
        """セッション完了APIのテスト"""
        # リセットして初期状態にする
        client.post('/api/timer/reset')
        
        response = client.post('/api/timer/complete')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        # 作業から短い休憩に切り替わる
        assert data['session_type'] == 'short_break'
        assert data['completed_sessions'] == 1
    
    def test_get_settings(self, client):
        """設定取得APIのテスト"""
        response = client.get('/api/settings')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        
        assert data['work_duration'] == 25
        assert data['short_break_duration'] == 5
        assert data['long_break_duration'] == 15
        assert data['sessions_until_long_break'] == 4
    
    def test_update_settings(self, client):
        """設定更新APIのテスト"""
        settings_data = {
            'work_duration': 30,
            'short_break_duration': 10,
            'long_break_duration': 20,
            'sessions_until_long_break': 6
        }
        
        response = client.post('/api/settings',
                             data=json.dumps(settings_data),
                             content_type='application/json')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['message'] == 'Settings updated successfully'
        
        # 設定が実際に更新されたか確認
        response = client.get('/api/settings')
        data = json.loads(response.data)
        assert data['work_duration'] == 30
        assert data['short_break_duration'] == 10
    
    def test_update_settings_partial(self, client):
        """部分的な設定更新APIのテスト"""
        settings_data = {
            'work_duration': 35
        }
        
        response = client.post('/api/settings',
                             data=json.dumps(settings_data),
                             content_type='application/json')
        
        assert response.status_code == 200
        
        # 他の設定は変更されていないことを確認
        response = client.get('/api/settings')
        data = json.loads(response.data)
        assert data['work_duration'] == 35
        assert data['short_break_duration'] == 5  # 変更されない


@pytest.mark.unit
class TestFlaskErrorHandling:
    """Flaskエラーハンドリングのテスト"""
    
    def test_404_error(self, client):
        """404エラーのテスト"""
        response = client.get('/nonexistent-endpoint')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
        assert 'not found' in data['error'].lower()
    
    def test_invalid_json_request(self, client):
        """無効なJSONリクエストのテスト"""
        response = client.post('/api/settings',
                             data='invalid json',
                             content_type='application/json')
        
        assert response.status_code == 400 or response.status_code == 500
    
    @patch('app.pomodoro_timer.start')
    def test_api_exception_handling(self, mock_start, client):
        """API例外処理のテスト"""
        mock_start.side_effect = Exception("Test exception")
        
        response = client.post('/api/timer/start')
        
        assert response.status_code == 500
        data = json.loads(response.data)
        assert 'error' in data


@pytest.mark.unit
class TestFlaskIntegration:
    """Flask統合テスト"""
    
    def test_timer_workflow(self, client):
        """タイマーの基本ワークフローテスト"""
        # 1. 初期状態確認
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['status'] == 'stopped'
        assert data['session_type'] == 'work'
        
        # 2. タイマー開始
        response = client.post('/api/timer/start')
        data = json.loads(response.data)
        assert data['status'] == 'running'
        
        # 3. 一時停止
        response = client.post('/api/timer/pause')
        data = json.loads(response.data)
        assert data['status'] == 'paused'
        
        # 4. 再開
        response = client.post('/api/timer/start')
        data = json.loads(response.data)
        assert data['status'] == 'running'
        
        # 5. リセット
        response = client.post('/api/timer/reset')
        data = json.loads(response.data)
        assert data['status'] == 'stopped'
        assert data['remaining_time'] == 1500
    
    def test_session_completion_workflow(self, client):
        """セッション完了ワークフローテスト"""
        # 初期化
        client.post('/api/timer/reset')
        
        # 作業セッション完了
        response = client.post('/api/timer/complete')
        data = json.loads(response.data)
        assert data['session_type'] == 'short_break'
        assert data['completed_sessions'] == 1
        
        # 休憩セッション完了
        response = client.post('/api/timer/complete')
        data = json.loads(response.data)
        assert data['session_type'] == 'work'
        assert data['completed_sessions'] == 1
    
    def test_long_break_after_four_sessions(self, client):
        """4セッション後の長い休憩テスト"""
        # 初期化
        client.post('/api/timer/reset')
        
        # 4回の作業セッション完了をシミュレート
        for i in range(4):
            # 作業セッション完了
            response = client.post('/api/timer/complete')
            data = json.loads(response.data)
            
            if i < 3:
                assert data['session_type'] == 'short_break'
                # 休憩完了
                client.post('/api/timer/complete')
            else:
                # 4回目は長い休憩
                assert data['session_type'] == 'long_break'
                assert data['completed_sessions'] == 4
    
    def test_settings_persistence(self, client):
        """設定の永続化テスト"""
        # 設定変更
        settings_data = {'work_duration': 40}
        client.post('/api/settings',
                   data=json.dumps(settings_data),
                   content_type='application/json')
        
        # タイマーリセット後も設定が維持されることを確認
        client.post('/api/timer/reset')
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['total_time'] == 40 * 60  # 新しい設定が反映される


@pytest.mark.unit
class TestResponseFormat:
    """レスポンス形式のテスト"""
    
    def test_timer_status_response_format(self, client):
        """タイマー状態レスポンス形式のテスト"""
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        
        # 必要なフィールドがすべて含まれていることを確認
        required_fields = [
            'status', 'session_type', 'remaining_time',
            'total_time', 'completed_sessions', 'is_complete'
        ]
        
        for field in required_fields:
            assert field in data
        
        # データ型の確認
        assert isinstance(data['status'], str)
        assert isinstance(data['session_type'], str)
        assert isinstance(data['remaining_time'], int)
        assert isinstance(data['total_time'], int)
        assert isinstance(data['completed_sessions'], int)
        assert isinstance(data['is_complete'], bool)
    
    def test_settings_response_format(self, client):
        """設定レスポンス形式のテスト"""
        response = client.get('/api/settings')
        data = json.loads(response.data)
        
        # 必要なフィールドがすべて含まれていることを確認
        required_fields = [
            'work_duration', 'short_break_duration',
            'long_break_duration', 'sessions_until_long_break'
        ]
        
        for field in required_fields:
            assert field in data
            assert isinstance(data[field], int)
    
    def test_content_type_headers(self, client):
        """Content-Typeヘッダーのテスト"""
        response = client.get('/api/timer/status')
        assert 'application/json' in response.content_type
        
        response = client.get('/')
        assert 'text/html' in response.content_type
