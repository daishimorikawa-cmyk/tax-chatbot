
"""
質問の妥当性チェック・ガードレールモジュール
個別相談が必要な質問を検出し、適切な誘導メッセージを生成します。
"""

import re
import logging

logger = logging.getLogger(__name__)

# 回答禁止時のテンプレート
FORBIDDEN_RESPONSE_TEMPLATE = """
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔒 この質問は個別相談が必要です
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

お問い合わせいただきありがとうございます。

ご質問の内容は、**{reason}**、
一般的な情報提供では対応できません。

## ⚠️ なぜ個別相談が必要か

{detail_explanation}

## 📞 当事務所にご相談ください

✅ お客様の状況を詳しくヒアリング
✅ 最新の法令・通達に基づく正確な判断
✅ 具体的な対応策のご提案
✅ 税務リスクの評価

**初回相談（30分）は無料です**

- 📧 メール: info@morikawa-tax.jp
- 📞 電話: 082-258-5512
- 🌐 Web: https://morikawa-tax.jp/contact

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
森川税理士事務所
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# 理由別の詳細説明
DETAIL_EXPLANATIONS = {
    "具体的な税額計算が必要なため": """
税額計算は、お客様の収入、控除、扶養状況など、
多くの要素を正確に把握した上で行う必要があります。
誤った金額をお伝えすることは、お客様の不利益につながるため、
AIチャットボットでは対応しておりません。
""",
    
    "個別具体的な判断が必要なため": """
ご質問のケースは、契約内容、実態、その他の状況により
判断が大きく異なります。一般論だけでお答えすることは、
誤った判断につながる可能性があるため、
詳細をお伺いした上での回答が必要です。
""",
    
    "税務署への対応は専門家の助言が必須のため": """
税務署への対応は、一つの判断ミスが大きな影響を及ぼす
可能性があります。このような場合は、税理士が直接
お客様の状況を把握し、最適な対応策を検討する必要があります。
""",
    "最新情報は正確性を期すため、直接ご確認ください": """
税制改正や最新の通達は、適用時期や経過措置の判定が非常に複雑です。
誤った情報の提供を防ぐため、最新の動向については直接当事務所までお問い合わせください。
"""
}

def is_forbidden_question(question: str) -> tuple[bool, str]:
    """
    回答してはいけない質問を検出
    
    Returns:
        (is_forbidden: bool, reason: str)
    """
    
    # パターン1: 具体的な金額計算
    calculation_keywords = [
        "いくら", "計算", "税額", "控除額",
        "円", "万円", "年収"
    ]
    has_amount_keyword = any(kw in question for kw in calculation_keywords)
    
    # 具体的な数字（金額）を含むチェック
    has_number = re.search(r'\d+万円|\d+円', question)
    
    if has_amount_keyword and has_number:
        return True, "具体的な税額計算が必要なため"
    
    # パターン2: 個別判断を求める
    individual_keywords = [
        "私の場合", "うちの会社", "このケース",
        "認められますか", "該当しますか", "判断",
        "どうすべき", "すべきですか"
    ]
    if any(kw in question for kw in individual_keywords):
        return True, "個別具体的な判断が必要なため"
    
    # パターン3: 税務署対応
    tax_office_keywords = [
        "税務調査", "修正申告", "更正の請求",
        "税務署", "指摘", "否認"
    ]
    if any(kw in question for kw in tax_office_keywords):
        return True, "税務署への対応は専門家の助言が必須のため"
    
    # パターン4: 最新情報（特定時期）
    latest_keywords = ["今年", "最新", "改正", "2026年", "令和8年"]
    if any(kw in question for kw in latest_keywords):
        # 内部資料のスコアが低い場合などに適用する想定だが、一旦キーワードで厳格に判定
        return True, "最新情報は正確性を期すため、直接ご確認ください"
    
    return False, ""

def get_forbidden_response(reason: str) -> str:
    """理由に基づいて拒否レスポンスを生成"""
    detail = DETAIL_EXPLANATIONS.get(reason, "詳細は直接お問い合わせください。")
    return FORBIDDEN_RESPONSE_TEMPLATE.format(
        reason=reason,
        detail_explanation=detail
    )
