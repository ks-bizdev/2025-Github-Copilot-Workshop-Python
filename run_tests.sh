#!/bin/bash
# テスト実行スクリプト

echo "=== ポモドーロタイマー アプリケーション テスト実行 ==="
echo

# 仮想環境の確認
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "警告: 仮想環境がアクティブではありません"
    echo "仮想環境をアクティベートしてください:"
    echo "source .venv/bin/activate"
    exit 1
fi

echo "仮想環境: $VIRTUAL_ENV"
echo "Python: $(python --version)"
echo

# テストディレクトリの存在確認
if [ ! -d "tests" ]; then
    echo "エラー: testsディレクトリが見つかりません"
    exit 1
fi

echo "=== 利用可能なテストコマンド ==="
echo "1. すべてのテスト実行:"
echo "   python -m pytest"
echo
echo "2. 単体テストのみ:"
echo "   python -m pytest tests/unit -m unit"
echo
echo "3. 統合テストのみ:"
echo "   python -m pytest tests/integration -m integration"
echo
echo "4. カバレッジ付きテスト:"
echo "   python -m pytest --cov=models --cov=app --cov-report=html"
echo
echo "5. 詳細出力:"
echo "   python -m pytest -v"
echo
echo "6. 特定のテストファイル:"
echo "   python -m pytest tests/unit/test_pomodoro.py"
echo
echo "7. 特定のテストクラス:"
echo "   python -m pytest tests/unit/test_pomodoro.py::TestPomodoroTimer"
echo
echo "8. 特定のテストメソッド:"
echo "   python -m pytest tests/unit/test_pomodoro.py::TestPomodoroTimer::test_initial_state"
echo

# デフォルトでは基本的なテストを実行
if [ "$1" == "" ]; then
    echo "=== デフォルト: 全テスト実行 (単体テストのみ) ==="
    python -m pytest tests/unit -m unit -v
else
    case $1 in
        "all")
            echo "=== 全テスト実行 ==="
            python -m pytest -v
            ;;
        "unit")
            echo "=== 単体テスト実行 ==="
            python -m pytest tests/unit -m unit -v
            ;;
        "integration")
            echo "=== 統合テスト実行 ==="
            python -m pytest tests/integration -m integration -v
            ;;
        "coverage")
            echo "=== カバレッジ付きテスト実行 ==="
            python -m pytest --cov=models --cov=app --cov-report=term-missing --cov-report=html
            echo "HTMLレポート: htmlcov/index.html"
            ;;
        "fast")
            echo "=== 高速テスト実行 (長時間テストを除く) ==="
            python -m pytest -m "not slow" -v
            ;;
        *)
            echo "=== カスタムテスト実行: $1 ==="
            python -m pytest $1 -v
            ;;
    esac
fi

echo
echo "テスト実行完了"
