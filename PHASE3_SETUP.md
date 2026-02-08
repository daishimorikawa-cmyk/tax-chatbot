# Phase 3 セットアップ手順書 (Perplexity API統合)

このドキュメントでは、Web検索機能（Perplexity API）を有効にするための手順を説明します。

## 1. 依存関係のインストール

新しいパッケージ `httpx` が必要です。以下のコマンドを実行してください。

```bash
pip install -r requirements.txt
```

## 2. APIキーの設定

`.env` ファイルに Perplexity API キーを追加します。

1. [Perplexity AI Settings](https://www.perplexity.ai/settings/api) から API キーを取得します。
2. `.env` ファイルを開き、以下の行にキーを記入します。

```env
PERPLEXITY_API_KEY=pplx-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

※ キーは `pplx-` で始まる必要があります。

## 3. 動作確認

### テストスクリプトの実行
API単体での動作を確認するには、以下のコマンドを実行します。

```bash
python src/perplexity_search.py
```

### アプリケーションの起動
Streamlitを起動して、最新情報を質問してみてください。

```bash
streamlit run src/app.py
```

**テストに最適な質問例:**
- 「2024年の定額減税について教えてください」
- 「インボイス制度の最新の改正点は？」
- 「最近の物価高騰に対する税制上の支援策はありますか？」

## 4. 検索ロジックの仕組み

1. **内部資料優先**: まず当事務所の知識ベースを検索します。
2. **スコア判定**: 検索結果の類似度スコアが **0.5以上** であれば、内部資料のみで回答します。
3. **自動補完**: スコアが **0.5未満** または **0件** の場合、Perplexity APIを使用してWebから最新情報を取得します。
4. **ハイブリッド回答**: AIが内部資料とWeb情報の両方を整理し、信頼性と最新性を両立させた回答を生成します。
