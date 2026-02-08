"""
税目自動判定モジュール
ユーザーの質問から関連する税目を推定します。
"""

import re
from typing import List, Dict

# 税目キーワード辞書
TAX_KEYWORDS = {
    '所得税': [
        '確定申告', '所得税', '青色申告', '白色申告', 'e-Tax', 'イータックス',
        '所得控除', '医療費控除', '扶養控除', '配偶者控除',
        '給与所得', '事業所得', '雑所得', '譲渡所得',
        '源泉徴収', '年末調整', '必要経費',
        '個人事業主', 'フリーランス', '副業',
    ],
    
    '消費税': [
        '消費税', 'インボイス', '適格請求書', '仕入税額控除',
        '課税事業者', '免税事業者', '簡易課税', '原則課税',
        '軽減税率', '標準税率', '8%', '10%',
        '特定期間', '基準期間', '課税売上高', '免税',
    ],
    
    '法人税': [
        '法人税', '法人', '会社', '株式会社', '合同会社',
        '決算', '申告', '中間申告',
        '別表', '法人税別表', '役員報酬', '役員給与',
        '交際費', '寄付金', '減価償却', '繰越欠損金',
        '税務調査', '更正', '過大役員給与',
    ],
    
    '相続贈与': [
        '相続税', '贈与税', '相続', '贈与',
        '基礎控除', '相続税基礎控除',
        '遺産', '相続人', '被相続人', '遺言',
        '暦年贈与', '相続時精算課税',
        '小規模宅地', '配偶者控除',
    ],
}

def classify_tax_category(query: str) -> List[str]:
    """
    質問文から関連する税目を判定
    
    Args:
        query: ユーザーの質問
        
    Returns:
        関連する税目のリスト（優先順）
    """
    if not query:
        return ['総合']
        
    query_lower = query.lower()
    scores = {}
    
    # 各税目のキーワードマッチング
    for tax_cat, keywords in TAX_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword.lower() in query_lower:
                # 完全に一致する場合や含まれる場合にスコア加算
                # キーワードの長さで重み付け（長いキーワードほど重要）
                score += len(keyword)
        
        if score > 0:
            scores[tax_cat] = score
    
    # スコア順にソート
    sorted_categories = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    
    # 上位の税目を返す
    result = [cat for cat, score in sorted_categories]
    
    # どの税目にも該当しない場合は「総合」をデフォルトにする
    if not result:
        result = ['総合']
    else:
        # 常に「総合」も検索対象に含める（横断的な資料があるため）
        if '総合' not in result:
            result.append('総合')
            
    return result

def get_search_priority(query: str) -> Dict[str, int]:
    """
    税目ごとの検索優先度（取得件数などの指標）を取得
    """
    categories = classify_tax_category(query)
    priority = {}
    
    for i, cat in enumerate(categories):
        if i == 0:
            priority[cat] = 3  # 最優先
        elif i == 1:
            priority[cat] = 2
        else:
            priority[cat] = 1
            
    # 総合は最低限確保
    if '総合' not in priority:
        priority['総合'] = 2
        
    return priority

if __name__ == "__main__":
    # テスト
    test_queries = [
        "インボイス制度の導入時期は？",
        "確定申告で医療費控除を受けたい",
        "法人の役員報酬について",
        "相続税の基礎控除を教えて",
        "一般的な税務相談です"
    ]
    
    for q in test_queries:
        print(f"質問: {q}")
        print(f"判定: {classify_tax_category(q)}")
        print("-" * 20)

# 質問タイプキーワード
QUESTION_TYPE_KEYWORDS = {
    '違い・比較': [
        '違い', '比較', 'どっち', 'どちら', '差', '相違', '対比', 'メリット', 'デメリット'
    ],
    '手続き': [
        '方法', '出し方', 'やり方', '手順', '流れ', '申請', '届出', '提出', '手続き', '開始', '登録'
    ],
    '金額・計算': [
        'いくら', '計算', '税額', '控除額', '上限', '金額', 'シミュレーション', '算出', '納税額'
    ],
    '期限': [
        '期限', 'いつまで', '締切', '期日', '納付日', '振替日'
    ],
    '一般知識': [
        'とは', 'どういう', '概要', '仕組み', '内容', '基本'
    ]
}

def classify_question_type(query: str) -> str:
    """
    質問文から質問タイプを判定
    """
    if not query:
        return '一般知識'
        
    query_lower = query.lower()
    scores = {t: 0 for t in QUESTION_TYPE_KEYWORDS.keys()}
    
    for q_type, keywords in QUESTION_TYPE_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in query_lower:
                # 特定のタイプには加重配分
                weight = 2.0 if q_type != '一般知識' else 1.0
                scores[q_type] += len(keyword) * weight
    
    # 最高スコアのタイプを返す
    max_score = 0
    best_type = '一般知識'
    
    # 優先順にチェック
    for q_type in ['違い・比較', '手続き', '金額・計算', '期限', '一般知識']:
        if scores[q_type] > max_score:
            max_score = scores[q_type]
            best_type = q_type
            
    return best_type
