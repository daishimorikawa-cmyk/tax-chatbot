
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
    ) -> str:
        """
        決定されたモードに基づき回答を生成
        """
        mode = self.select_response_mode(search_results)
        context = self._format_knowledge(search_results)
        
        system_prompt = f"""あなたは{office_name}のAI税務アシスタントです。
実務的で信頼性の高い回答を提供してください。

【読みやすさのルール】
- 重要な用語は **太字** にする
- 適宜 ━━━━━━━━━━━━━━━━━━━━━━ を使って区切る
- セクション間には空行を入れる
"""

        if mode == "knowledge_only":
            # モード1: ナレッジのみ（最も詳細）
            user_prompt = f"""
## ✅ 事務所の専門資料に基づく詳細回答

【内部資料】
{context}

【質問】
{user_question}

【回答形式】
## 📋 概要
## 🔍 詳しい説明（事務所知見をフル活用）
## 💡 実務上のポイント
## 📖 具体的なケーススタディ
## ⚠️ 注意点
## 📞 個別相談のご案内

【指示】
- 事務所独自の判断基準や裁決事例を中心に、**1500〜2000文字程度**で詳しく作成してください。
- Perplexity検索は使用せず、内部資料のみで回答してください。
- 事務所の専門知見を最大限に活用してください。
"""
            max_tokens = 5000

        elif mode == "knowledge_primary":
            # モード2: ナレッジ中心 + Perplexity補足（中程度）
            user_prompt = f"""
## 💡 事務所資料と最新情報の統合回答

【内部資料】
{context}

【質問】
{user_question}

【回答形式】
## 📋 概要
## 🔍 詳しい説明（知見と一般論の統合）
## 💡 実務上のポイント
## ⚠️ 注意点
## 📞 個別相談のご案内

【指示】
- 事務所資料を中心に、Perplexityで最新情報を補足し、**1000〜1500文字程度**で回答してください。
- 「事務所資料によれば...」「最新情報としては...」という形でソースを使い分けて解説してください。
"""
            max_tokens = 3000

        else:
            # モード3: Perplexityのみ（シンプルで自然な回答）
            user_prompt = f"""
【質問】
{user_question}

【回答の方針】
この質問に対して、詳しく分かりやすく回答してください。

以下の点を含めてください:
- 原則的な扱い
- 例外や特殊なケース（あれば）
- 実務上の注意点

構成や表現はあなたの判断で最適な形にしてください。
"""
            max_tokens = 2000

        return self._call_perplexity(system_prompt, user_prompt, max_tokens)

    def _format_knowledge(self, results: List[Dict]) -> str:
        if not results: return "（関連データなし）"
        formatted = ""
        # スコアが高い上位に絞る
        relevant_results = [r for r in results if r['score'] >= 0.7]
        if not relevant_results: return "（直接関連する事務所資料なし）"
        
        for i, r in enumerate(relevant_results[:3], 1):
            source = r.get('file_name', '不明')
            formatted += f"\n--- 事務所資料{i} (出典: {source}, スコア: {r['score']:.2f}) ---\n{r['text']}\n"
        return formatted

    def _call_perplexity(self, system_prompt: str, user_prompt: str, max_tokens: int) -> str:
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
            "max_tokens": max_tokens,
            "temperature": 0.2,  # 0.3 → 0.2 に下げて、より正確な回答を促す
            "search_domain_filter": ["nta.go.jp", "mof.go.jp"],
            "return_citations": True,
            "search_recency_filter": "month"  # 最新1ヶ月の情報を優先
        }

        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
                answer = result["choices"][0]["message"]["content"]
                
                # 引用リンクを追加（クリック可能な形式）
                citations = result.get("citations", [])
                if citations:
                    answer += "\n\n━━━━━━━━━━━━━━━━━━━━━━\n"
                    answer += "### 📚 参照した情報源\n\n"
                    unique_citations = list(dict.fromkeys(citations))
                    for i, citation in enumerate(unique_citations[:5], 1):
                        # クリック可能なMarkdown形式のリンク
                        answer += f"{i}. [{citation}]({citation})\n"
                
                # 個別相談案内を末尾に追加
                answer += "\n\n━━━━━━━━━━━━━━━━━━━━━━\n"
                answer += "### 📞 個別相談のご案内\n\n"
                answer += "この回答は一般的な情報提供です。お客様の具体的な状況に応じた正確な判断のため、当事務所までご相談ください。\n\n"
                answer += "- 📞 **電話**: 082-258-5512\n"
                answer += "- 📧 **メール**: info@morikawa-tax.jp\n"
                answer += "- **初回相談（30分）は無料です**\n"
                
                return answer
        except Exception as e:
            raise Exception(f"回答生成エラー: {str(e)}")
