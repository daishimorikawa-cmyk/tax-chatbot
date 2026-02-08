"""
簡易ベクトルDB検索スクリプト

pickle形式で保存されたベクトルDBを検索します。
"""

import pickle
from pathlib import Path
from typing import List, Dict
import numpy as np
from sentence_transformers import SentenceTransformer


def cosine_similarity(a, b):
    """コサイン類似度を計算"""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def search_vectordb(query: str, top_k: int = 5, min_score: float = 0.0):
    """ベクトルDBから類似文書を検索"""
    
    # ベクトルDBをロード
    vectordb_path = Path("data/vectorstore_simple/vectordb.pkl")
    
    if not vectordb_path.exists():
        print(f"❌ ベクトルDBが見つかりません: {vectordb_path}")
        return []
    
    print(f"📂 ベクトルDBをロード中... ({vectordb_path})")
    with open(vectordb_path, 'rb') as f:
        data = pickle.load(f)
    
    chunks = data['chunks']
    metadatas = data['metadatas']
    embeddings = np.array(data['embeddings'])
    model_name = data['model_name']
    
    print(f"✅ ロード完了")
    print(f"  総チャンク数: {len(chunks)}")
    print(f"  ベクトル次元: {embeddings.shape[1]}")
    print(f"  モデル: {model_name}")
    print()
    
    # 埋め込みモデルをロード
    print(f"📥 埋め込みモデルをロード中...")
    model = SentenceTransformer(model_name)
    print(f"✅ モデルのロード完了")
    print()
    
    # クエリをベクトル化
    print(f"🔍 検索中: 「{query}」")
    query_embedding = model.encode([query])[0]
    
    # 類似度計算
    similarities = []
    for idx, emb in enumerate(embeddings):
        similarity = cosine_similarity(query_embedding, emb)
        if similarity >= min_score:
            similarities.append({
                "index": idx,
                "score": float(similarity),
                "text": chunks[idx],
                "metadata": metadatas[idx]
            })
    
    # スコアでソート
    similarities.sort(key=lambda x: x['score'], reverse=True)
    
    # Top-K取得
    results = similarities[:top_k]
    
    print(f"✅ {len(results)}件の結果を発見")
    print()
    
    return results


def display_results(results: List[Dict], max_text_length: int = 200):
    """検索結果を表示"""
    if not results:
        print("関連する文書が見つかりませんでした。")
        return
    
    print("="*70)
    print(f"📚 検索結果 ({len(results)}件)")
    print("="*70)
    print()
    
    for idx, result in enumerate(results, 1):
        text = result['text']
        if len(text) > max_text_length:
            text = text[:max_text_length] + "..."
        
        metadata = result['metadata']
        
        print(f"【{idx}】 {metadata['source']}")
        print(f"類似度: {result['score']:.2%}")
        print(f"種別: {metadata['file_type']}")
        print(f"内容: {text}")
        print("-"*70)
        print()


def main():
    print("="*70)
    print("🔍 税務相談AIチャットボット - ベクトルDB検索テスト")
    print("="*70)
    print()
    
    # テストクエリ
    test_queries = [
        "消費税の軽減税率について",
        "インボイス制度とは",
        "役員報酬の決め方",
        "確定申告の期限",
        "相続税の計算方法"
    ]
    
    for query in test_queries:
        print("\n" + "="*70)
        print(f"クエリ: {query}")
        print("="*70)
        print()
        
        results = search_vectordb(query, top_k=3, min_score=0.3)
        display_results(results, max_text_length=150)
        
        # 次のクエリまで区切り
        input("Enterキーを押すと次の検索を実行します...")
        print("\n\n")


if __name__ == "__main__":
    main()
