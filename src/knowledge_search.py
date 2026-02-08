"""
知識ベース検索モジュール (Pickleベース)
ChromaDBの問題を回避するため、NumpyとPickleを使用して類似度検索とメタデータフィルタリングを実装します。
"""

import os
import pickle
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging
import numpy as np
from sentence_transformers import SentenceTransformer

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KnowledgeSearch:
    """知識ベース検索クラス (Pickle/Numpy版)"""
    
    def __init__(
        self,
        persist_directory: str = "./data/vectorstore",
        collection_name: str = "tax_knowledge", # 互換性のために保持
        embedding_model: str = "intfloat/multilingual-e5-large"
    ):
        self.persist_directory = Path(persist_directory)
        self.db_path = self.persist_directory / "vectordb.pkl"
        self.model_name = embedding_model
        
        # データベースのロード
        self.data = self._load_db()
        
        # 埋め込みモデルのロード
        logger.info(f"📥 埋め込みモデルをロード中: {embedding_model}")
        self.embedding_model = SentenceTransformer(embedding_model)
        logger.info("✅ 埋め込みモデルのロード完了")

    def _load_db(self) -> Dict:
        """Pickleからデータをロード"""
        if not self.db_path.exists():
            logger.warning(f"⚠️ ベクトルDBが見つかりません: {self.db_path}")
            return {"chunks": [], "metadatas": [], "embeddings": []}
        
        try:
            with open(self.db_path, 'rb') as f:
                data = pickle.load(f)
            logger.info(f"✅ ベクトルDBをロードしました: {len(data.get('chunks', []))} チャンク")
            return data
        except Exception as e:
            logger.error(f"❌ ベクトルDBのロードに失敗: {str(e)}")
            return {"chunks": [], "metadatas": [], "embeddings": []}

    def _cosine_similarity(self, a, b):
        """コサイン類似度を計算"""
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_score: float = 0.0,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict]:
        """
        類似文書を検索（メタデータフィルタ対応）
        """
        chunks = self.data.get("chunks", [])
        metadatas = self.data.get("metadatas", [])
        embeddings = self.data.get("embeddings", [])
        
        if not chunks:
            return []

        # クエリをベクトル化
        query_embedding = self.embedding_model.encode([query])[0]
        
        results = []
        for i, emb in enumerate(embeddings):
            # メタデータフィルタリング
            if filter_dict:
                match = True
                meta = metadatas[i]
                for key, value in filter_dict.items():
                    if key == "tax_category" and isinstance(value, dict) and "$in" in value:
                        if meta.get(key) not in value["$in"]:
                            match = False
                            break
                    elif meta.get(key) != value:
                        match = False
                        break
                if not match:
                    continue

            # 類似度計算
            score = self._cosine_similarity(query_embedding, emb)
            
            if score >= min_score:
                results.append({
                    "text": chunks[i],
                    "score": float(score),
                    "source": metadatas[i].get("source", "unknown"),
                    "file_name": metadatas[i].get("file_name", metadatas[i].get("source", "unknown")),
                    "tax_category": metadatas[i].get("tax_category", "その他"),
                    "metadata": metadatas[i]
                })
        
        # スコア順にソート
        results.sort(key=lambda x: x['score'], reverse=True)
        return results[:top_k]

    def multi_query_search(self, question: str, top_k: int = 5) -> List[Dict]:
        """
        複数クエリで検索して、最高スコアの結果を統合して返す
        """
        queries = self._improve_search_query(question)
        logger.info(f"🔍 拡張検索クエリ: {queries}")
        
        all_results = []
        for query in queries:
            results = self.search(query, top_k=top_k, min_score=0.3)
            all_results.extend(results)
        
        # 重複排除（テキストの冒頭部分で判定）
        seen_texts = set()
        unique_results = []
        for result in all_results:
            text_key = result['text'][:100]
            if text_key not in seen_texts:
                seen_texts.add(text_key)
                unique_results.append(result)
        
        # 全体でスコア順にソートして返し
        unique_results.sort(key=lambda x: x['score'], reverse=True)
        return unique_results[:top_k]

    def _improve_search_query(self, question: str) -> List[str]:
        """検索クエリのバリエーションを生成"""
        queries = [question]
        
        # 特定パターンの順序入れ替え
        replacements = {
            "給与と外注費": ["外注費と給与", "外注費 給与"],
            "外注費と給与": ["給与と外注費", "給与 外注費"],
            "AとBの違い": ["BとAの違い", "A B 違い"],
            "できますか": ["可能", "認められる"],
        }
        
        for pattern, alternatives in replacements.items():
            if pattern in question:
                for alt in alternatives:
                    queries.append(question.replace(pattern, alt))
        
        # 漢字キーワードの抽出
        import re
        keywords = re.findall(r'[\u4e00-\u9fff]+', question)
        if len(keywords) >= 2:
            queries.append(" ".join(keywords[:3]))
            
        return list(dict.fromkeys(queries))[:3] # ユニークな上位3つ

    def smart_search(
        self,
        query: str,
        top_k: int = 3
    ) -> Tuple[List[Dict], List[str]]:
        """
        質問から税目を自動判定して検索（スマート検索）
        """
        # クラスメソッド内インポート（循環参照回避）
        from tax_classifier import classify_tax_category
        
        detected_categories = classify_tax_category(query)
        logger.info(f"🔍 判定された税目: {', '.join(detected_categories)}")
        
        # 判定された税目でフィルタリング検索
        filter_dict = {"tax_category": {"$in": detected_categories}}
        results = self.search(query, top_k=top_k, min_score=0.3, filter_dict=filter_dict)
        
        return results, detected_categories

    def get_stats(self) -> Dict:
        """統計情報を取得"""
        return {
            "total_chunks": len(self.data.get("chunks", [])),
            "db_path": str(self.db_path),
            "status": "ready" if len(self.data.get("chunks", [])) > 0 else "empty"
        }

class KnowledgeSearchWithContext:
    """互換性のためのラッパークラス"""
    def __init__(self, **kwargs):
        self.searcher = KnowledgeSearch(**kwargs)
    
    def search_with_context(self, query: str, top_k: int = 3, min_score: float = 0.3):
        results = self.searcher.search(query=query, top_k=top_k, min_score=min_score)
        context = ""
        if not results:
            context = "関連する資料が見つかりませんでした。"
        else:
            parts = []
            for i, r in enumerate(results, 1):
                parts.append(f"【参考資料{i}】({r['tax_category']}) 出典: {r['file_name']}\n{r['text']}")
            context = "\n\n".join(parts)
        return results, context
    
    def get_stats(self) -> Dict:
        return self.searcher.get_stats()
