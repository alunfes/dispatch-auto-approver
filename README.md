# Claude Cowork Auto Approver (macOS)

Claude Desktop (Cowork) の画面を前面に維持しながら、右側テキストエリアの自動スクロールと、承認ボタンの画像認識クリックを行う Python ツールです。

## 機能

- Claude ウィンドウを定期的にアクティブ化
- 右側エリアを数秒おきにスクロール
- 承認ボタン（「常に許可」「許可」「一時的に許可」など）をテンプレート画像で検出
- 検出したボタンを自動クリック（`--auto-approve`）
- 手動モードでは `F8` キーでクリック
- 起動/停止をシェルスクリプトで簡略化（`start.sh` / `stop.sh`）

## セットアップ

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## macOS 権限

`システム設定 > プライバシーとセキュリティ` で実行端末に以下を許可:

- アクセシビリティ
- 画面収録

## テンプレート画像

`templates/` に以下ファイル名でボタン画像（実画面から切り抜き）を配置してください。

- `always_allow.png`
- `allow_once.png`
- `allow.png`
- `temporary_allow.png`

少なくとも1枚あれば起動可能です。テーマや表示倍率が変わる場合は、同環境で再切り出ししてください。

## 使い方

### バックグラウンド起動（自動承認ON）

```bash
./start.sh
```

- PID: `.helper.pid`
- ログ: `helper.log`

### 停止

```bash
./stop.sh
```

### フォアグラウンド実行（手動確認）

```bash
python app.py
```

この場合は検出時に `F8` でクリックします。

## 主なオプション

```bash
python app.py --auto-approve \
  --interval 2.0 \
  --scroll-amount -420 \
  --confidence 0.90 \
  --click-cooldown 1.2
```

- `--interval`: 監視ループ間隔(秒)
- `--scroll-amount`: スクロール量（負で下方向）
- `--confidence`: テンプレート一致しきい値
- `--click-cooldown`: 連続クリック防止クールダウン
- `--app-name`: 対象アプリ名（デフォルト `Claude`）

## トラブルシュート

- 検出しない: テンプレートを同じ表示倍率/テーマで再作成、`--confidence` を 0.85 付近まで調整。
- クリック位置がズレる: 複数ディスプレイ時はメインディスプレイ配置を見直し。
- 前面化しない: `--app-name` が `Claude` と一致しているか確認。
