
"""
AI回答生成モジュール - シンプル回答モード制御版
スコアとヒット件数のみに基づくシンプルなルールで、
回答の深さと使用リソースを制御します。
"""

import os
import httpx
import json
import re
from typing import List, Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class AIResponder:
    """Perplexity APIを使用した統合回答生成クラス"""
    
    def __init__(self, model: str = "sonar-pro"):
        self.api_key = os.getenv("PERPLEXITY_API_KEY")
        self.model = model
        self.api_url = "https://api.perplexity.ai/chat/completions"
        if not self.api_key:
            raise ValueError("PERPLEXITY_API_KEYが設定されていません。")

    def select_response_mode(self, search_results: List[Dict]) -> str:
        """
        検索結果から回答モードを決定（超厳格版）
        
        スコア0.85以上を「高精度」、0.90以上を「最高精度」として判定：
        - knowledge_only: 最高精度資料が複数（スコア≥0.90が2件以上）
        - knowledge_primary: 高精度資料が1つ以上（スコア≥0.85が1件以上）
        - perplexity_only: スコア0.85未満（一般知識のみ）
        """
        if not search_results or len(search_results) == 0:
            return "perplexity_only"
        
        max_score = max(r['score'] for r in search_results)
        very_high_score_count = len([r for r in search_results if r['score'] >= 0.90])  # 最高精度
        high_score_count = len([r for r in search_results if r['score'] >= 0.85])  # 高精度
        
        # ケース1: 最高精度の資料が複数 → ナレッジのみで十分
        if max_score >= 0.90 and very_high_score_count >= 2:
            return "knowledge_only"
        
        # ケース2: 高精度の資料が1つ以上 → ナレッジ中心、Perplexityで補足
        elif max_score >= 0.85 and high_score_count >= 1:
            return "knowledge_primary"
        
        # ケース3: スコア0.85未満 → Perplexityのみ（一切ナレッジを使わない）
        else:
            return "perplexity_only"

    def generate_response(
        self,
        user_question: str,
        search_results: List[Dict],
        q_category_label: str = None,
        office_name: str = "森川税理士事務所",
        office_phone: str = "082-258-5512"
    ) -> Dict:
        """
        決定されたモードに基づき回答を生成（Perplexity API 2回呼び出し）
        
        Returns:
            Dict: {
                'mode': str,  # 'knowledge_primary' or 'perplexity_only'
                'knowledge_summary': str or None,  # 事務所資料の整理（Perplexityで整理）
                'perplexity_response': str,  # Perplexityの検索結果（そのまま）
                'citations': List[str]  # Perplexityの引用リンク
            }
        """
        mode = self.select_response_mode(search_results)
        
        if mode == "knowledge_only" or mode == "knowledge_primary":
            # ナレッジ優先モード: 2段階処理
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # 処理1: 事務所資料の整理（Perplexityで整理）
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            knowledge_texts = []
            for result in search_results[:5]:
                knowledge_texts.append(result['text'])
            knowledge_context = "\n\n".join(knowledge_texts)
            
            knowledge_summary = self._summarize_knowledge_with_perplexity(
                user_question, knowledge_context
            )
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # 処理2: 一般的な説明（Perplexityで検索）
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            perplexity_data = self._get_perplexity_search(user_question)
            
            return {
                'mode': 'knowledge_primary',
                'knowledge_summary': knowledge_summary,
                'perplexity_response': perplexity_data['content'],
                'citations': perplexity_data['citations']
            }
        else:
            # Perplexityのみモード（検索のみ）
            perplexity_data = self._get_perplexity_search(user_question)
            
            return {
                'mode': 'perplexity_only',
                'knowledge_summary': None,
                'perplexity_response': perplexity_data['content'],
                'citations': perplexity_data['citations']
            }
    
    def _summarize_knowledge_with_perplexity(self, question: str, knowledge_context: str) -> str:
        """
        処理1: 事務所資料をPerplexity APIで整理
        （search_recency_filter なし = Web検索しない、資料整理のみ）
        """
        system_prompt = """あなたは税理士事務所のAI税務アシスタントです。
提供された事務所資料を整理して分かりやすく説明してください。

【読みやすさのルール】
- 重要な用語は **太字** にする
- 適宜 ━━━━━━━━━━━━━━━━━━━━━━ を使って区切る
- セクション間には空行を入れる
"""
        
        user_prompt = f"""
以下の事務所資料に基づいて、「{question}」について説明してください。

【事務所資料】
{knowledge_context}

【指示】
- 事務所資料の内容を整理して、分かりやすく説明
- 判断基準、ポイント、注意点を含める
- 800〜1,200文字程度
- 構成は自由（見出し、箇条書きなど使ってOK）
"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 2500,
            "temperature": 0.2
            # return_citations と search_recency_filter は指定しない
            # → Web検索せず、提供された資料のみを整理
        }
        
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
                
                return result["choices"][0]["message"]["content"]
        except Exception as e:
            raise Exception(f"事務所資料の整理エラー: {str(e)}")
    
    def _get_perplexity_search(self, question: str) -> Dict:
        """
        処理2: Perplexity APIでWeb検索して一般的な説明を取得
        （search_recency_filter あり = Web検索する）
        """
        system_prompt = """あなたは税務の専門家です。
質問に対して、一般的な説明と税務上の扱いを詳しく回答してください。

【読みやすさのルール】
- 重要な用語は **太字** にする
- 適宜 ━━━━━━━━━━━━━━━━━━━━━━ を使って区切る
- セクション間には空行を入れる
"""
        
        user_prompt = f"""
【質問】
{question}

【回答の方針】
この質問に対して、一般的な説明と税務上の扱いを詳しく回答してください。

以下の点を含めてください:
- 基本的な定義や概念
- 原則的な扱い
- 判断のポイント
- 例外や特殊なケース（あれば）
- 実務上の注意点

**800〜1,200文字程度**で、詳しく分かりやすく説明してください。
構成や表現はあなたの判断で最適な形にしてください。
"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "max_tokens": 2000,
            "temperature": 0.2,
            "return_citations": True,
            "search_recency_filter": "month"
            # Web検索して最新情報を含める
        }
        
        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
                
                content = result["choices"][0]["message"]["content"]
                citations = result.get("citations", [])
                
                return {
                    'content': content,
                    'citations': list(dict.fromkeys(citations))  # 重複削除
                }
        except Exception as e:
            raise Exception(f"一般的な説明の取得エラー: {str(e)}")
