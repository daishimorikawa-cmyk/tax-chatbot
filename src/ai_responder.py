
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
        検索結果から回答モードを決定（シンプル版）
        """
        if not search_results or len(search_results) == 0:
            return "perplexity_only"
        
        max_score = max(r['score'] for r in search_results)
        high_score_count = len([r for r in search_results if r['score'] >= 0.75]) # 閾値をやや高めに設定
        
        # ルール1: 高スコアが複数 → ナレッジ優先
        if max_score >= 0.82 and high_score_count >= 2:
            return "knowledge_primary"
        
        # ルール2: 高スコアが1つ（または最高スコアがそこそこ高い） → ナレッジ + Web
        elif max_score >= 0.75:
            return "knowledge_with_web"
        
        # ルール3: スコア低い → Perplexity（一般知識）のみ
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

        if mode == "knowledge_primary":
            # モード1: 内部ナレッジ優先（詳細）
            user_prompt = f"""
## 🔍 事務所内部資料に基づく詳細回答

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
- 事務所独自の判断基準や裁決事例を中心に、1500〜2000文字程度で詳しく作成してください。
- Web情報は最新の法令確認などの補足に留めてください。
"""
            max_tokens = 5000

        elif mode == "knowledge_with_web":
            # モード2: ナレッジ + Web（中程度）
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
- 事務所資料とWebからの最新情報を50:50の割合で統合し、1000〜1500文字程度で回答してください。
- 「事務所資料によれば...」「一般的には...」という形でソースを使い分けて解説してください。
"""
            max_tokens = 3000

        else:
            # モード3: Perplexityのみ（簡潔）
            user_prompt = f"""
## 🌐 一般的な税務知識に基づく回答

【質問】
{user_question}

【状況】
この件に関する直接的な事務所内部資料が見つからなかったため、一般的な税務知識に基づき回答します。

【回答形式】
━━━━━━━━━━━━━━━━━━━━━━
## 📋 一般的な回答
## 💡 判断のポイント
## ⚠️ 重要な注意
## 📞 個別相談のご案内（誘導を強調）
━━━━━━━━━━━━━━━━━━━━━━

【指示】
- 400〜600文字程度で簡潔に回答してください。
- 内部資料の的外れな引用は一切行わないでください。
- 個別具体的な判断には事務所への直接相談が必須であることを強調してください。
"""
            max_tokens = 1500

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
            "temperature": 0.3,
            "search_domain_filter": ["nta.go.jp", "mof.go.jp"],
            "return_citations": True
        }

        try:
            with httpx.Client(timeout=60.0) as client:
                response = client.post(self.api_url, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
                answer = result["choices"][0]["message"]["content"]
                
                citations = result.get("citations", [])
                if citations:
                    answer += "\n\n━━━━━━━━━━━━━━━━━━━━━━\n"
                    answer += "📚 参照した外部情報源\n\n"
                    unique_citations = list(dict.fromkeys(citations))
                    for i, citation in enumerate(unique_citations[:5], 1):
                        answer += f"{i}. {citation}\n"
                return answer
        except Exception as e:
            raise Exception(f"回答生成エラー: {str(e)}")
