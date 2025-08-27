"""
ポモドーロタイマー Web アプリケーション

Flask を使用したポモドーロテクニックタイマーの実装
"""

from flask import Flask, render_template, request, jsonify
import os
from models.pomodoro import PomodoroTimer

# Flaskアプリケーションの初期化
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# グローバルなタイマーインスタンス（本格的な実装では Redis などを使用）
pomodoro_timer = PomodoroTimer()


@app.route('/')
def index():
    """メインページを表示"""
    return render_template('index.html')


@app.route('/api/timer/status', methods=['GET'])
def get_timer_status():
    """現在のタイマー状態を取得"""
    try:
        status = pomodoro_timer.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/timer/start', methods=['POST'])
def start_timer():
    """タイマーを開始"""
    try:
        pomodoro_timer.start()
        status = pomodoro_timer.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/timer/pause', methods=['POST'])
def pause_timer():
    """タイマーを一時停止"""
    try:
        pomodoro_timer.pause()
        status = pomodoro_timer.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/timer/reset', methods=['POST'])
def reset_timer():
    """タイマーをリセット"""
    try:
        pomodoro_timer.reset()
        status = pomodoro_timer.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/timer/complete', methods=['POST'])
def complete_session():
    """現在のセッションを完了し、次のセッションに切り替え"""
    try:
        pomodoro_timer.complete_session()
        status = pomodoro_timer.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """現在の設定を取得"""
    try:
        settings = {
            'work_duration': pomodoro_timer.work_duration // 60,
            'short_break_duration': pomodoro_timer.short_break_duration // 60,
            'long_break_duration': pomodoro_timer.long_break_duration // 60,
            'sessions_until_long_break': pomodoro_timer.sessions_until_long_break
        }
        return jsonify(settings)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/settings', methods=['POST'])
def update_settings():
    """設定を更新"""
    try:
        data = request.get_json()
        pomodoro_timer.update_settings(
            work_duration=data.get('work_duration'),
            short_break_duration=data.get('short_break_duration'),
            long_break_duration=data.get('long_break_duration'),
            sessions_until_long_break=data.get('sessions_until_long_break')
        )
        return jsonify({'message': 'Settings updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """404エラーハンドラー"""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """500エラーハンドラー"""
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    # 開発環境でのみデバッグモードを有効化
    debug_mode = os.environ.get('FLASK_ENV') == 'development'
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)