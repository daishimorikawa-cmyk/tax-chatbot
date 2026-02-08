# 森川税理士事務所 税務相談AIチャットボット

税務に関する質問に自動で回答するAIチャットボットです。事務所の知識ベースと最新の税務情報を組み合わせて、正確で実務的な回答を提供します。

## 🎯 主な機能

- 📚 **1,058チャンクの税務知識ベース**
- 🔍 **高精度ベクトル検索**（日本語対応）
- 🤖 **OpenAI GPT-3.5-turboによる詳細な回答生成**
- 💬 **使いやすいチャットUI**
- 💰 **低コスト運用**（1回約0.1〜0.3円）

## 🚀 セットアップ手順

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env.example` を `.env` にコピーして、APIキーを設定します：

```bash
cp .env.example .env
```

`.env` ファイルを編集：

```env
OPENAI_API_KEY=sk-your-actual-api-key-here
OFFICE_NAME=森川税理士事務所
OFFICE_OWNER=森川大史
OFFICE_PHONE=XXX-XXXX-XXXX
```

### 3. ベクトルデータベースの構築

```bash
python build_vectordb.py
```

### 4. アプリケーションの起動

```bash
streamlit run src/app.py
```

ブラウザで http://localhost:8501 にアクセスしてください。

## 📁 プロジェクト構成

```
tax-chatbot/
├── src/
│   ├── app.py                  # メインアプリケーション
│   ├── ai_responder.py         # AI回答生成
│   ├── config.py               # 設定管理
│   ├── knowledge_search.py     # ベクトル検索
│   ├── perplexity_search.py    # Web検索（オプション）
│   ├── tax_classifier.py       # 質問分類
│   ├── guardrails.py           # 回答制限
│   └── vectordb.py             # ベクトルDB構築
├── knowledge/                   # 知識ベース（PDFなど）
├── data/
│   └── vectorstore/            # ベクトルDB保存先
├── .env                        # 環境変数（要作成）
├── .env.example                # 環境変数テンプレート
├── requirements.txt            # 依存パッケージ
└── README.md                   # このファイル
```

## 💡 使い方

1. 質問を入力欄に記入
2. 「送信」ボタンをクリック
3. AIが関連資料を検索し、回答を生成

## 📝 ドキュメント

- `PROGRESS.md` - 開発進捗管理
- `PHASE3_SETUP.md` - Perplexity API統合手順
- `PHASE4_SETUP.md` - AI回答生成機能セットアップ

## ⚠️ 注意事項

- OpenAI APIキーが必須です（Phase 4）
- Perplexity APIキーはオプションです（Phase 3）
- 知識ベースに税務資料を配置してください

## 📞 お問い合わせ

ご不明な点がございましたら、お気軽にお問い合わせください。

---

© 2026 森川税理士事務所
