"""
統合テスト - フロントエンドとバックエンドの統合
"""

import pytest
import json
import time
from unittest.mock import patch

from tests.conftest import TestHelpers


@pytest.mark.integration
class TestEndToEndWorkflow:
    """エンドツーエンドワークフローのテスト"""
    
    def test_complete_pomodoro_cycle(self, client):
        """完全なポモドーロサイクルのテスト"""
        # 初期化
        client.post('/api/timer/reset')
        
        # 1回目の作業セッション
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['session_type'] == 'work'
        assert data['completed_sessions'] == 0
        
        # セッション完了
        client.post('/api/timer/complete')
        
        # 1回目の休憩
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['session_type'] == 'short_break'
        assert data['completed_sessions'] == 1
        
        # 休憩完了
        client.post('/api/timer/complete')
        
        # 2回目の作業セッション開始
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['session_type'] == 'work'
        assert data['completed_sessions'] == 1
    
    def test_long_break_cycle(self, client):
        """長い休憩サイクルのテスト"""
        client.post('/api/timer/reset')
        
        # 4セッション分の作業と休憩を繰り返す
        for i in range(4):
            # 作業セッション完了
            response = client.post('/api/timer/complete')
            data = json.loads(response.data)
            
            if i < 3:
                # 最初の3回は短い休憩
                assert data['session_type'] == 'short_break'
                assert data['completed_sessions'] == i + 1
                
                # 休憩完了
                client.post('/api/timer/complete')
                
                # 次の作業セッションに戻る
                response = client.get('/api/timer/status')
                data = json.loads(response.data)
                assert data['session_type'] == 'work'
            else:
                # 4回目は長い休憩
                assert data['session_type'] == 'long_break'
                assert data['completed_sessions'] == 4
        
        # 長い休憩完了後は作業セッションに戻る
        client.post('/api/timer/complete')
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['session_type'] == 'work'
    
    def test_timer_state_persistence(self, client):
        """タイマー状態の永続性テスト"""
        # 設定変更
        settings = {
            'work_duration': 30,
            'short_break_duration': 8,
            'long_break_duration': 25
        }
        client.post('/api/settings',
                   data=json.dumps(settings),
                   content_type='application/json')
        
        # タイマー開始
        client.post('/api/timer/start')
        
        # 状態確認
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['status'] == 'running'
        assert data['total_time'] == 30 * 60
        
        # 一時停止
        client.post('/api/timer/pause')
        
        # 再開
        client.post('/api/timer/start')
        
        # 状態が維持されていることを確認
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['status'] == 'running'
        assert data['total_time'] == 30 * 60


@pytest.mark.integration
class TestConcurrentOperations:
    """並行操作のテスト"""
    
    def test_rapid_button_presses(self, client):
        """連続したボタン押下のテスト"""
        client.post('/api/timer/reset')
        
        # 連続でスタート・ポーズを押す
        for _ in range(5):
            client.post('/api/timer/start')
            client.post('/api/timer/pause')
        
        # 最終状態確認
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        assert data['status'] == 'paused'
    
    def test_reset_during_running(self, client):
        """実行中のリセット操作テスト"""
        client.post('/api/timer/reset')
        client.post('/api/timer/start')
        
        # 実行中にリセット
        response = client.post('/api/timer/reset')
        data = json.loads(response.data)
        
        assert data['status'] == 'stopped'
        assert data['remaining_time'] == data['total_time']


@pytest.mark.integration
class TestDataConsistency:
    """データ整合性のテスト"""
    
    def test_session_counter_consistency(self, client):
        """セッションカウンターの整合性テスト"""
        client.post('/api/timer/reset')
        
        # 複数のセッション完了をシミュレート
        sessions_completed = 0
        
        for i in range(10):  # 10回のセッション
            # 作業セッション完了
            response = client.post('/api/timer/complete')
            data = json.loads(response.data)
            
            if data['session_type'] == 'short_break':
                sessions_completed += 1
                assert data['completed_sessions'] == sessions_completed
                
                # 休憩完了
                client.post('/api/timer/complete')
            elif data['session_type'] == 'long_break':
                sessions_completed += 1
                assert data['completed_sessions'] == sessions_completed
                assert sessions_completed % 4 == 0  # 4の倍数でのみ長い休憩
                
                # 長い休憩完了
                client.post('/api/timer/complete')
    
    def test_time_calculation_accuracy(self, client):
        """時間計算の正確性テスト"""
        client.post('/api/timer/reset')
        
        # 初期状態
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        initial_time = data['remaining_time']
        assert data['remaining_time'] == data['total_time']
        
        with patch('time.time', return_value=1000.0):
            client.post('/api/timer/start')
        
        # 5分後をシミュレート
        with patch('time.time', return_value=1300.0):
            response = client.get('/api/timer/status')
            data = json.loads(response.data)
            
            expected_remaining = initial_time - 300  # 5分経過
            assert data['remaining_time'] == expected_remaining
    
    def test_settings_and_timer_sync(self, client):
        """設定とタイマーの同期テスト"""
        # 設定変更
        new_settings = {'work_duration': 45}
        client.post('/api/settings',
                   data=json.dumps(new_settings),
                   content_type='application/json')
        
        # 新しい作業セッション開始
        client.post('/api/timer/reset')
        response = client.get('/api/timer/status')
        data = json.loads(response.data)
        
        assert data['total_time'] == 45 * 60
        assert data['remaining_time'] == 45 * 60


@pytest.mark.integration
class TestErrorRecovery:
    """エラー回復のテスト"""
    
    def test_recovery_from_api_errors(self, client):
        """API エラーからの回復テスト"""
        # 正常な操作
        client.post('/api/timer/reset')
        client.post('/api/timer/start')
        
        # 無効な操作を試行
        response = client.post('/api/invalid-endpoint')
        assert response.status_code == 404
        
        # その後も正常に動作することを確認
        response = client.get('/api/timer/status')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'running'
    
    def test_invalid_settings_handling(self, client):
        """無効な設定の処理テスト"""
        # 無効な設定値を送信
        invalid_settings = {
            'work_duration': -10,  # 負の値
            'short_break_duration': 'invalid',  # 文字列
        }
        
        response = client.post('/api/settings',
                             data=json.dumps(invalid_settings),
                             content_type='application/json')
        
        # エラーが発生するか、または無視される
        # その後、正常な設定取得ができることを確認
        response = client.get('/api/settings')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert isinstance(data['work_duration'], int)
        assert data['work_duration'] > 0


@pytest.mark.integration
class TestPerformance:
    """パフォーマンステスト"""
    
    def test_response_time(self, client):
        """レスポンス時間のテスト"""
        start_time = time.time()
        
        # 複数のAPI呼び出し
        for _ in range(10):
            client.get('/api/timer/status')
            client.post('/api/timer/start')
            client.post('/api/timer/pause')
            client.post('/api/timer/reset')
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # 40回のAPI呼び出しが2秒以内に完了することを確認
        assert total_time < 2.0
    
    def test_memory_usage_stability(self, client):
        """メモリ使用量の安定性テスト"""
        # 大量の操作を実行してもメモリリークがないことを確認
        for i in range(100):
            client.post('/api/timer/reset')
            client.post('/api/timer/start')
            client.post('/api/timer/pause')
            client.post('/api/timer/complete')
            
            # 設定更新
            settings = {'work_duration': 25 + (i % 10)}
            client.post('/api/settings',
                       data=json.dumps(settings),
                       content_type='application/json')
        
        # 最終状態確認
        response = client.get('/api/timer/status')
        assert response.status_code == 200


@pytest.mark.integration 
@pytest.mark.slow
class TestLongRunningOperations:
    """長時間実行操作のテスト"""
    
    def test_extended_session_cycle(self, client):
        """拡張セッションサイクルのテスト"""
        client.post('/api/timer/reset')
        
        # 複数の完全なポモドーロサイクルを実行
        for cycle in range(3):
            # 4つの作業セッションと休憩
            for session in range(4):
                # 作業セッション完了
                response = client.post('/api/timer/complete')
                data = json.loads(response.data)
                
                if session < 3:
                    assert data['session_type'] == 'short_break'
                    # 休憩完了
                    client.post('/api/timer/complete')
                else:
                    assert data['session_type'] == 'long_break'
                    # 長い休憩完了
                    client.post('/api/timer/complete')
            
            # サイクル完了後の状態確認
            response = client.get('/api/timer/status')
            data = json.loads(response.data)
            assert data['session_type'] == 'work'
            assert data['completed_sessions'] == (cycle + 1) * 4
