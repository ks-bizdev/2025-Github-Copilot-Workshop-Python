/**
 * ポモドーロタイマー - メインJavaScriptファイル
 * 
 * このファイルは、ポモドーロタイマーのフロントエンド機能を提供します。
 * タイマー制御、UI更新、API通信、通知機能などを含みます。
 */

class PomodoroApp {
    constructor() {
        // 設定
        this.config = window.POMODORO_CONFIG || {
            API_BASE_URL: '/api',
            DEFAULT_WORK_DURATION: 25 * 60,
            DEFAULT_BREAK_DURATION: 5 * 60,
            DEFAULT_LONG_BREAK_DURATION: 15 * 60,
            SESSIONS_UNTIL_LONG_BREAK: 4,
            UPDATE_INTERVAL: 1000
        };
        
        // DOM要素
        this.elements = {
            timer: document.getElementById('timer'),
            minutes: document.getElementById('minutes'),
            seconds: document.getElementById('seconds'),
            startPauseBtn: document.getElementById('start-pause-btn'),
            resetBtn: document.getElementById('reset-btn'),
            sessionType: document.getElementById('session-type'),
            completedSessions: document.getElementById('completed-sessions'),
            progressBar: document.getElementById('progress-bar'),
            timerContainer: document.querySelector('.timer-container')
        };
        
        // 状態管理
        this.state = {
            status: 'stopped',
            sessionType: 'work',
            remainingTime: this.config.DEFAULT_WORK_DURATION,
            totalTime: this.config.DEFAULT_WORK_DURATION,
            completedSessions: 0,
            isComplete: false
        };
        
        // タイマー関連
        this.updateInterval = null;
        this.lastUpdateTime = null;
        
        // 通知設定
        this.notificationsEnabled = false;
        this.audioContext = null;
        
        // イベントリスナーをバインド
        this.bindEvents();
        
        console.log('PomodoroApp initialized');
    }
    
    /**
     * アプリケーションを初期化
     */
    async init() {
        try {
            // ローカルストレージから設定を読み込み
            this.loadSettings();
            
            // 通知権限をチェック
            await this.checkNotificationPermission();
            
            // サーバーから初期状態を取得
            await this.fetchTimerStatus();
            
            // UI を更新
            this.updateUI();
            
            console.log('PomodoroApp initialized successfully');
        } catch (error) {
            console.error('Failed to initialize PomodoroApp:', error);
            this.showError('アプリケーションの初期化に失敗しました');
        }
    }
    
    /**
     * イベントリスナーを設定
     */
    bindEvents() {
        // ボタンクリックイベント
        this.elements.startPauseBtn?.addEventListener('click', () => this.toggleTimer());
        this.elements.resetBtn?.addEventListener('click', () => this.resetTimer());
        
        // キーボードショートカット
        document.addEventListener('keydown', (e) => {
            if (e.target.tagName === 'INPUT') return; // 入力フィールドでは無効
            
            switch (e.code) {
                case 'Space':
                    e.preventDefault();
                    this.toggleTimer();
                    break;
                case 'KeyR':
                    e.preventDefault();
                    this.resetTimer();
                    break;
            }
        });
        
        // ページの可視性変更時の処理
        document.addEventListener('visibilitychange', () => {
            if (!document.hidden && this.state.status === 'running') {
                this.fetchTimerStatus(); // ページが再表示されたら状態を同期
            }
        });
        
        // ウィンドウのアンロード前
        window.addEventListener('beforeunload', () => {
            this.saveSettings();
        });
    }
    
    /**
     * タイマーの開始/一時停止を切り替え
     */
    async toggleTimer() {
        try {
            if (this.state.status === 'running') {
                await this.pauseTimer();
            } else {
                await this.startTimer();
            }
        } catch (error) {
            console.error('Failed to toggle timer:', error);
            this.showError('タイマーの操作に失敗しました');
        }
    }
    
    /**
     * タイマーを開始
     */
    async startTimer() {
        const response = await this.apiCall('POST', '/timer/start');
        if (response.success) {
            this.state = { ...this.state, ...response.data };
            this.startUpdateLoop();
            this.updateUI();
        }
    }
    
    /**
     * タイマーを一時停止
     */
    async pauseTimer() {
        const response = await this.apiCall('POST', '/timer/pause');
        if (response.success) {
            this.state = { ...this.state, ...response.data };
            this.stopUpdateLoop();
            this.updateUI();
        }
    }
    
    /**
     * タイマーをリセット
     */
    async resetTimer() {
        const response = await this.apiCall('POST', '/timer/reset');
        if (response.success) {
            this.state = { ...this.state, ...response.data };
            this.stopUpdateLoop();
            this.updateUI();
        }
    }
    
    /**
     * サーバーからタイマー状態を取得
     */
    async fetchTimerStatus() {
        const response = await this.apiCall('GET', '/timer/status');
        if (response.success) {
            const wasComplete = this.state.isComplete;
            this.state = { ...this.state, ...response.data };
            
            // セッション完了通知
            if (!wasComplete && this.state.isComplete) {
                this.handleSessionComplete();
            }
            
            // 実行中の場合は更新ループを開始
            if (this.state.status === 'running') {
                this.startUpdateLoop();
            } else {
                this.stopUpdateLoop();
            }
            
            this.updateUI();
        }
    }
    
    /**
     * 定期更新ループを開始
     */
    startUpdateLoop() {
        if (this.updateInterval) return;
        
        this.updateInterval = setInterval(async () => {
            await this.fetchTimerStatus();
        }, this.config.UPDATE_INTERVAL);
    }
    
    /**
     * 定期更新ループを停止
     */
    stopUpdateLoop() {
        if (this.updateInterval) {
            clearInterval(this.updateInterval);
            this.updateInterval = null;
        }
    }
    
    /**
     * UIを更新
     */
    updateUI() {
        this.updateTimerDisplay();
        this.updateButtons();
        this.updateSessionInfo();
        this.updateProgressBar();
        this.updateContainerClass();
    }
    
    /**
     * タイマー表示を更新
     */
    updateTimerDisplay() {
        const minutes = Math.floor(this.state.remainingTime / 60);
        const seconds = this.state.remainingTime % 60;
        
        if (this.elements.minutes) {
            this.elements.minutes.textContent = minutes.toString().padStart(2, '0');
        }
        if (this.elements.seconds) {
            this.elements.seconds.textContent = seconds.toString().padStart(2, '0');
        }
    }
    
    /**
     * ボタン状態を更新
     */
    updateButtons() {
        const startPauseBtn = this.elements.startPauseBtn;
        if (!startPauseBtn) return;
        
        if (this.state.status === 'running') {
            startPauseBtn.innerHTML = '<span class="btn-icon">⏸️</span><span class="btn-text">一時停止</span>';
            startPauseBtn.className = 'btn btn-pause';
            startPauseBtn.setAttribute('aria-label', 'タイマーを一時停止');
        } else {
            startPauseBtn.innerHTML = '<span class="btn-icon">▶️</span><span class="btn-text">開始</span>';
            startPauseBtn.className = 'btn btn-primary';
            startPauseBtn.setAttribute('aria-label', 'タイマーを開始');
        }
    }
    
    /**
     * セッション情報を更新
     */
    updateSessionInfo() {
        const sessionType = this.elements.sessionType;
        const completedSessions = this.elements.completedSessions;
        
        if (sessionType) {
            let icon, text;
            switch (this.state.sessionType) {
                case 'work':
                    icon = '💼';
                    text = '作業セッション';
                    break;
                case 'short_break':
                    icon = '☕';
                    text = '短い休憩';
                    break;
                case 'long_break':
                    icon = '🛋️';
                    text = '長い休憩';
                    break;
                default:
                    icon = '⏰';
                    text = 'セッション';
            }
            
            sessionType.innerHTML = `<span class="session-icon">${icon}</span><span class="session-text">${text}</span>`;
        }
        
        if (completedSessions) {
            completedSessions.textContent = this.state.completedSessions.toString();
        }
    }
    
    /**
     * プログレスバーを更新
     */
    updateProgressBar() {
        const progressBar = this.elements.progressBar;
        if (!progressBar) return;
        
        const progress = ((this.state.totalTime - this.state.remainingTime) / this.state.totalTime) * 100;
        progressBar.style.width = `${Math.max(0, Math.min(100, progress))}%`;
    }
    
    /**
     * コンテナのクラスを更新
     */
    updateContainerClass() {
        const container = this.elements.timerContainer;
        if (!container) return;
        
        // 既存のセッションクラスを削除
        container.classList.remove('session-work', 'session-break');
        
        // 新しいクラスを追加
        if (this.state.sessionType === 'work') {
            container.classList.add('session-work');
        } else {
            container.classList.add('session-break');
        }
    }
    
    /**
     * セッション完了時の処理
     */
    async handleSessionComplete() {
        console.log('Session completed!');
        
        // フラッシュアニメーション
        this.elements.timerContainer?.classList.add('flash');
        setTimeout(() => {
            this.elements.timerContainer?.classList.remove('flash');
        }, 3000);
        
        // 通知を表示
        this.showNotification();
        
        // 音声通知を再生
        this.playNotificationSound();
        
        // 自動的に次のセッションに切り替え（5秒後）
        setTimeout(async () => {
            try {
                const response = await this.apiCall('POST', '/timer/complete');
                if (response.success) {
                    this.state = { ...this.state, ...response.data };
                    this.updateUI();
                }
            } catch (error) {
                console.error('Failed to complete session:', error);
            }
        }, 5000);
    }
    
    /**
     * 通知を表示
     */
    showNotification() {
        if (!this.notificationsEnabled) return;
        
        const title = 'ポモドーロタイマー';
        let body;
        
        switch (this.state.sessionType) {
            case 'work':
                body = '作業セッションが完了しました！休憩時間です。';
                break;
            case 'short_break':
            case 'long_break':
                body = '休憩時間が終了しました！次の作業を始めましょう。';
                break;
            default:
                body = 'セッションが完了しました！';
        }
        
        if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(title, {
                body: body,
                icon: '/static/images/favicon.ico',
                badge: '/static/images/favicon.ico'
            });
        }
    }
    
    /**
     * 通知音を再生
     */
    playNotificationSound() {
        try {
            // 簡単なビープ音を生成
            if (!this.audioContext) {
                this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            }
            
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);
            
            oscillator.frequency.setValueAtTime(800, this.audioContext.currentTime);
            gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.5);
            
            oscillator.start();
            oscillator.stop(this.audioContext.currentTime + 0.5);
        } catch (error) {
            console.warn('Failed to play notification sound:', error);
        }
    }
    
    /**
     * 通知権限をチェック
     */
    async checkNotificationPermission() {
        if (!('Notification' in window)) {
            console.log('このブラウザは通知をサポートしていません');
            return;
        }
        
        if (Notification.permission === 'granted') {
            this.notificationsEnabled = true;
        } else if (Notification.permission === 'default') {
            // 後でユーザーに許可を求める
            this.showNotificationModal();
        }
    }
    
    /**
     * 通知許可モーダルを表示
     */
    showNotificationModal() {
        const modal = document.getElementById('notification-modal');
        if (!modal) return;
        
        modal.style.display = 'flex';
        
        const allowBtn = document.getElementById('allow-notifications');
        const denyBtn = document.getElementById('deny-notifications');
        
        allowBtn?.addEventListener('click', async () => {
            const permission = await Notification.requestPermission();
            this.notificationsEnabled = permission === 'granted';
            modal.style.display = 'none';
        });
        
        denyBtn?.addEventListener('click', () => {
            this.notificationsEnabled = false;
            modal.style.display = 'none';
        });
    }
    
    /**
     * 設定をローカルストレージに保存
     */
    saveSettings() {
        const settings = {
            notificationsEnabled: this.notificationsEnabled,
            // 他の設定もここに追加
        };
        
        try {
            localStorage.setItem('pomodoroSettings', JSON.stringify(settings));
        } catch (error) {
            console.warn('Failed to save settings:', error);
        }
    }
    
    /**
     * ローカルストレージから設定を読み込み
     */
    loadSettings() {
        try {
            const settings = localStorage.getItem('pomodoroSettings');
            if (settings) {
                const parsed = JSON.parse(settings);
                this.notificationsEnabled = parsed.notificationsEnabled || false;
                // 他の設定もここで読み込み
            }
        } catch (error) {
            console.warn('Failed to load settings:', error);
        }
    }
    
    /**
     * API呼び出し
     */
    async apiCall(method, endpoint, data = null) {
        try {
            const url = this.config.API_BASE_URL + endpoint;
            const options = {
                method: method,
                headers: {
                    'Content-Type': 'application/json',
                },
            };
            
            if (data) {
                options.body = JSON.stringify(data);
            }
            
            const response = await fetch(url, options);
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.message || 'API call failed');
            }
            
            return { success: true, data: result };
        } catch (error) {
            console.error('API call failed:', error);
            return { success: false, error: error.message };
        }
    }
    
    /**
     * エラーメッセージを表示
     */
    showError(message) {
        // 簡単なエラー表示（後でより良いUIに改善可能）
        console.error(message);
        alert(message); // 一時的な実装
    }
}

// アプリケーションをグローバルに公開
window.PomodoroApp = PomodoroApp;

// デバッグ用のヘルパー関数
window.debugPomodoro = function() {
    if (window.pomodoroApp) {
        console.log('Current state:', window.pomodoroApp.state);
        console.log('Config:', window.pomodoroApp.config);
    } else {
        console.log('PomodoroApp not initialized');
    }
};

console.log('Pomodoro JavaScript loaded successfully');
