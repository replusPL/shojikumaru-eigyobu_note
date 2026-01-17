# 📝 NoteAutoPilot

**Meta広告の運用代行・コンサル・優遇アカウントレンタル**をターゲット商材とした、集客用note記事を自動生成・投稿するツール

## 🎯 プロジェクトの目的

NoteAutoPilotは、Meta広告関連のサービス（運用代行・コンサル・優遇アカウントレンタル）の集客を目的とした、高品質なnote記事を自動で生成し、投稿までを一気通貫で行うPythonツールです。

### 主な機能

1. **トレンドリサーチ**: キーワードに基づいた最新トレンドの抽出
2. **競合分析**: 上位記事の構成分析
3. **タイトル生成**: クリック率の高いタイトル案を複数生成
4. **記事執筆**: Google GeminiまたはOpenAI GPTによるSEO最適化記事の自動生成
5. **ビジュアル強化**: AI図解生成（nanobanana）と画像の自動挿入
6. **自動投稿**: note.comへの下書き保存を自動化

## 🛠️ 技術スタック

- **言語**: Python 3.9以上
- **AI（記事生成）**: Google Gemini API (Gemini 2.0 Flash) または OpenAI API (GPT-4o/GPT-4o-mini)
- **AI（図解生成）**: nanobanana (Gemini 2.0 Flash Image)
- **検索**: DuckDuckGo Search API
- **画像**: Unsplash API
- **ブラウザ自動化**: Selenium + ChromeDriver
- **環境管理**: python-dotenv

## 📋 必要な準備

### 1. APIキーの取得

以下のAPIキーを取得してください：

#### OpenAI API（オプション - Gemini APIの代替）
1. [OpenAI Platform](https://platform.openai.com/)にアクセス
2. アカウント作成・ログイン
3. API Keys → Create new secret keyでキーを生成
4. 料金プラン: 従量課金制（記事1本あたり約$0.50-1.00程度）
5. Gemini APIが設定されている場合、OpenAIは使用されません（フォールバック用）

#### Google Gemini API（記事執筆 + 図解生成に使用、推奨）
1. [Google AI Studio](https://aistudio.google.com/app/apikey)にアクセス
2. Googleアカウントでログイン
3. 「Get API key」→「Create API key」でキーを生成
4. **Gemini 2.0 Flash**で記事執筆、**nanobanana (Gemini 2.0 Flash Image)** で図解画像を生成
5. **無料プラン**: 毎月1500リクエストまで無料（記事生成も図解生成も両方カバー可能）
6. OpenAI APIよりもコストが安く、無料枠が充実しているため推奨

#### Unsplash API（オプション）
1. [Unsplash Developers](https://unsplash.com/developers)にアクセス
2. アプリケーション登録
3. Access Keyを取得
4. 無料プラン: 50リクエスト/時間

#### note.comアカウント（投稿する場合）
- [note.com](https://note.com/)でアカウント作成
- メールアドレスとパスワードを準備

### 2. 環境構築

#### Pythonのインストール
```bash
# Python 3.9以上がインストールされているか確認
python --version

# 3.9未満の場合は最新版をインストール
# https://www.python.org/downloads/
```

#### Chrome/Chromiumのインストール
Seleniumでの自動操作に必要です。
```bash
# Ubuntu/Debian
sudo apt-get install chromium-browser

# macOS
brew install --cask google-chrome

# Windows
# https://www.google.com/chrome/ からインストール
```

## 🚀 セットアップ手順

### 1. リポジトリのクローン

```bash
git clone <repository-url>
cd eigyobu
```

### 2. 仮想環境の作成（推奨）

```bash
# 仮想環境の作成
python -m venv venv

# 仮想環境の有効化
# Linux/macOS:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 3. 依存パッケージのインストール

```bash
cd note_autopilot
pip install -r ../requirements.txt
```

### 4. 環境変数の設定

```bash
# .envファイルを作成
cp ../.env.example .env

# .envファイルを編集してAPIキーを設定
nano .env  # または好きなエディタで開く
```

`.env`ファイルの内容：
```env
# OpenAI API（必須）
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxx

# Google Gemini API（図解生成に必要）
GEMINI_API_KEY=your_gemini_api_key_here

# Unsplash API（オプション - 設定しない場合はダミー画像を使用）
UNSPLASH_ACCESS_KEY=your_unsplash_access_key

# note.comログイン情報（投稿する場合のみ）
NOTE_EMAIL=your_email@example.com
NOTE_PASSWORD=your_password

# アプリケーション設定
DEBUG_MODE=false
DEMO_MODE=false
HEADLESS_BROWSER=true
```

### 5. 動作確認

```bash
# 各モジュールの単体テスト
python modules/researcher.py    # リサーチ機能のテスト
python modules/writer.py        # 記事作成機能のテスト
python modules/visualizer.py   # ビジュアル機能のテスト
python modules/uploader.py     # アップロード機能のテスト（要note.com認証情報）
```

## 💡 使い方

### 基本的な使い方

```bash
# メインスクリプトを実行
python main.py
```

実行すると、以下のプロンプトが表示されます：

```
🎯 記事生成のメインキーワードを入力してください
   例: Meta広告 運用代行, Facebook広告 BAN対策, など

キーワード: Meta広告 BAN対策

📤 note.comへ自動アップロードしますか？ (y/N)
選択: n
```

### 処理の流れ

1. **STEP 1: Research & Title Generation**
   - トレンドワードの抽出
   - 競合記事の分析（上位5記事）
   - タイトル案の生成（5案）

2. **STEP 2: Article Structure & Content Creation**
   - ハイブリッド構成案の作成
   - 本文の執筆（3000-5000文字）

3. **STEP 3: Visual Enhancement**
   - Mermaid図解の生成
   - Unsplash画像の挿入

4. **STEP 4: Upload to note.com**（オプション）
   - note.comへ自動ログイン
   - 下書きとして保存

### 出力ファイル

すべての出力は`outputs/`ディレクトリに保存されます：

```
outputs/
├── research_results.json      # リサーチ結果
├── article_structure.json     # 記事構成
├── article_draft.md          # 初期ドラフト
├── article_final.md          # 完成版（図解・画像付き）
└── workflow_results.json     # 実行結果サマリー
```

## 🎨 カスタマイズ

### 記事のトーン・スタイルを変更

`modules/writer.py`の`write_article()`メソッド内のプロンプトを編集：

```python
# 例：よりカジュアルなトーンに変更
prompt = f"""あなたはフレンドリーなマーケターです。
読者に親しみやすく、わかりやすい記事を執筆してください。

記事タイトル: {title}
...
```

### 競合分析の記事数を変更

```python
# main.pyの中で
competitors = self.researcher.analyze_competitors(keyword, num_articles=10)  # 5→10に変更
```

### タイトル生成数を変更

```python
# main.pyの中で
titles = self.researcher.generate_titles(keyword, trends, competitors, num_titles=10)  # 5→10に変更
```

## 🔧 トラブルシューティング

### OpenAI APIエラー

```
❌ Error generating titles: API key is invalid
```

**解決策**:
- `.env`ファイルの`OPENAI_API_KEY`が正しく設定されているか確認
- APIキーにクレジットがあるか確認: https://platform.openai.com/account/billing

### Selenium/ChromeDriverエラー

```
❌ Error setting up WebDriver: 'chromedriver' executable needs to be in PATH
```

**解決策**:
- Chromeがインストールされているか確認
- `webdriver-manager`が自動でChromeDriverをダウンロードするはずですが、手動でインストールも可能：
  ```bash
  # Ubuntu
  sudo apt-get install chromium-chromedriver
  ```

### note.comログインエラー

```
❌ Login failed
```

**解決策**:
- `.env`の`NOTE_EMAIL`と`NOTE_PASSWORD`が正しいか確認
- note.comのログインページの構造が変わっている可能性があります
- `HEADLESS_BROWSER=false`に設定して、ブラウザの動作を目視確認

### メモリ不足エラー

```
MemoryError: Unable to allocate array
```

**解決策**:
- 競合分析の記事数を減らす
- より小さいOpenAIモデルを使用（GPT-4o → GPT-4o-mini）

## 📊 デモモード

APIキーなしでテストしたい場合、デモモードを使用できます：

```bash
# .envファイルで設定
DEMO_MODE=true
```

デモモードでは：
- 実際のAPI呼び出しは行われません
- ダミーデータが使用されます
- 処理フローの確認に便利です

## 🔐 セキュリティ注意事項

1. **APIキーの管理**
   - `.env`ファイルは絶対にGitにコミットしない
   - `.gitignore`に`.env`が含まれていることを確認

2. **note.comパスワード**
   - 環境変数として管理
   - 本番環境では専用アカウントを使用推奨

3. **スクレイピング**
   - 競合サイトへのアクセスは礼儀正しく（2秒間隔）
   - robots.txtを尊重

## 📈 コスト目安

### Google Gemini API（推奨）
- **記事1本あたり**: 無料枠内なら **0円**
- **無料プラン**: 月1500リクエストまで無料
- **月間100記事生成の場合**: 無料枠内なら **0円**（記事生成100回 + 図解生成200回程度でも無料枠内）

### OpenAI API（代替）
- **記事1本あたり**: GPT-4o使用で約$0.80-1.20、GPT-4o-mini使用で約$0.10-0.20
- **月間100記事生成の場合**: GPT-4o: $80-120/月、GPT-4o-mini: $10-20/月

### Unsplash API
- 無料プラン: 50リクエスト/時間（十分）

### 推奨構成（コスト最適化）
- **Gemini API**: 記事生成 + 図解生成 → **完全無料**（月1500リクエスト以内）
- **Unsplash API**: 画像取得 → 無料
- **合計**: 月間100記事でも **0円** で運用可能！

## 🤝 コントリビューション

バグ報告や機能追加の提案は、Issueでお願いします。

## 📄 ライセンス

MIT License

## ⚠️ 免責事項

- このツールは教育・研究目的で作成されています
- note.comの利用規約を遵守してください
- 生成されたコンテンツの品質・正確性は保証しません
- 商用利用は自己責任でお願いします

## 🎓 今後の拡張案

- [ ] GUI インターフェース
- [ ] スケジュール投稿機能
- [ ] A/Bテスト機能（複数タイトルでテスト）
- [ ] アナリティクス連携
- [ ] 他のCMS対応（WordPress、Medium等）
- [ ] 画像生成AI連携（DALL-E、Midjourney）

---

**開発者**: NoteAutoPilot Team
**バージョン**: 1.0.0
**最終更新**: 2024年
