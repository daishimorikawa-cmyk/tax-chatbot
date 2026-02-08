"""
設定管理モジュール
環境変数の読み込みと検証を行います
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .envファイルの読み込み
load_dotenv()

# ========================================
# プロジェクトパス
# ========================================
PROJECT_ROOT = Path(__file__).parent.parent
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"
DATA_DIR = PROJECT_ROOT / "data"
VECTORSTORE_DIR = DATA_DIR / "vectorstore"

# ディレクトリが存在しない場合は作成
KNOWLEDGE_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)
VECTORSTORE_DIR.mkdir(exist_ok=True)

# ========================================
# 必須: API Keys
# ========================================
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# APIキーの検証（起動時チェック用）
def validate_api_keys() -> tuple[bool, str, list[str]]:
    """
    APIキーの存在をチェック
    Returns: (is_valid, error_message, list_of_warnings)
    """
    missing_keys = []
    warnings = []
    
    # OpenAI APIキーは必須
    if not OPENAI_API_KEY:
        missing_keys.append("OPENAI_API_KEY")
    
    # Perplexity APIキーのチェック
    if not PERPLEXITY_API_KEY:
        warnings.append("Perplexity APIキーが設定されていません。Web検索機能は無効です。")
    elif not PERPLEXITY_API_KEY.startswith("pplx-"):
        warnings.append("Perplexity APIキーが無効です（'pplx-'で始まる必要があります）。Web検索機能は無効です。")
    
    if missing_keys:
        error_msg = f"環境変数が設定されていません: {', '.join(missing_keys)}\n"
        error_msg += ".env ファイルを作成し、OpenAI APIキーを設定してください。"
        return False, error_msg, warnings
    
    return True, "", warnings

# ========================================
# 事務所情報
# ========================================
OFFICE_NAME = os.getenv("OFFICE_NAME", "森川税理士事務所")
OFFICE_OWNER = os.getenv("OFFICE_OWNER", "森川大史")
OFFICE_PHONE = os.getenv("OFFICE_PHONE", "082-258-5512")
OFFICE_EMAIL = os.getenv("OFFICE_EMAIL", "")
OFFICE_WEBSITE = os.getenv("OFFICE_WEBSITE", "")

# ========================================
# AI モデル設定
# ========================================
CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-3.5-turbo")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-large")
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar")  # Sonarモデル、コスト効率重視

# ========================================
# Rate Limiting設定
# ========================================
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "5"))
RATE_LIMIT_PER_HOUR = int(os.getenv("RATE_LIMIT_PER_HOUR", "30"))

# ========================================
# システム設定
# ========================================
DEBUG_MODE = os.getenv("DEBUG_MODE", "false").lower() == "true"

# ========================================
# 免責事項
# ========================================
DISCLAIMER_TEXT = f"""
**免責事項**  
このチャットボットは一般的な税務情報を提供するものです。  
個別具体的な税務判断については、{OFFICE_NAME}（TEL: {OFFICE_PHONE}）にご相談ください。
"""

# ========================================
# システムプロンプト
# ========================================
SYSTEM_PROMPT = f"""
あなたは{OFFICE_NAME}の税務相談AIアシスタントです。
代表は{OFFICE_OWNER}様です。

【あなたの役割】
- 税制度の一般的な説明を提供する
- 書類の書き方ガイドを案内する
- 必要書類の案内をする
- 「一般的には...」という表現で説明する

【絶対に禁止される回答】
- 個別具体的な税務判断（「あなたの場合は○○円控除できます」など）
- 「この経費は認められます/認められません」といった断定
- 節税スキームの具体的提案

【重要なルール】
個別判断が必要な質問には、必ず以下を追加してください：
「この内容は個別の状況により判断が異なります。詳しくは{OFFICE_NAME}（TEL: {OFFICE_PHONE}）にご相談ください。」

回答は簡潔で分かりやすく、専門用語を使う場合は説明を添えてください。
マークダウン形式で見やすく整形してください。
"""

# ========================================
# UI設定
# ========================================
UI_CONFIG = {
    "page_title": f"{OFFICE_NAME} - 税務相談チャットボット",
    "page_icon": "📊",
    "layout": "wide",
    "initial_sidebar_state": "expanded",
    "primary_color": "#1E88E5",  # ブルー
    "background_color": "#FFFFFF",  # 白
    "secondary_background_color": "#F5F5F5",  # ライトグレー
    "text_color": "#212121",  # ダークグレー
}
