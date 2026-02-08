"""
Perplexity検索モジュール - 改善版 (Phase C)
国税庁・財務省などの公式サイト情報を優先し、詳細な構造で最新税務情報を取得します。
"""

import httpx
import os
import json
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

def search_tax_info_dict(query: str) -> Dict:
    """
    Perplexity APIを使用して最新の税務情報を検索 (Sonarモデル)
    """
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        return {'content': '', 'citations': [], 'status': 'no_api_key'}

    # 税務特化の強化クエリ
    current_year = datetime.now().year
    enhanced_query = f"日本 {query} 税務 {current_year}年 国税庁 財務省 最新情報"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "sonar",
        "messages": [
            {
                "role": "system",
                "content": """あなたは税理士事務所の上級コンサルタントです。
クライアントには常に詳細で実務的な回答を提供してください。
簡潔すぎる回答、抽象的な説明、表面的な内容は避け、
必ず具体例、判断基準、実務上のアドバイスを含めた
プロフェッショナルな回答を作成してください。
回答は必ず2500文字以上とし、各セクションを充実させてください。"""
            },
            {
                "role": "user",
                "content": enhanced_query
            }
        ],
        "max_tokens": 6000,
        "temperature": 0.3,
        "return_citations": True
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                "https://api.perplexity.ai/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            res_data = response.json()
            
            content = res_data['choices'][0]['message']['content']
            citations = res_data.get('citations', [])
            
            # 公的機関ドメインの自動判別
            official_sources = [c for c in citations if any(domain in c for domain in ['go.jp', 'nta.go.jp', 'mof.go.jp'])]

            return {
                'content': content,
                'citations': citations,
                'official_sources': official_sources,
                'status': 'success'
            }
    except Exception as e:
        logger.error(f"Perplexity API Error: {str(e)}")
        return {'content': '', 'citations': [], 'status': 'error', 'error': str(e)}

def needs_latest_info(query: str) -> bool:
    """最新情報が必要な質問かチェック (令和/最新/改正などのキーワード)"""
    keywords = ['最新', '改正', '変更', '新しい', '今年', '令和', 'R', 'いつから', '導入']
    return any(kw in query for kw in keywords)
