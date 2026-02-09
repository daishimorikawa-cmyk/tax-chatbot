"""
統合テスト: ベクトル検索 + Perplexity API 2段階処理

事務所資料の整理とPerplexity検索の両方をテストします。
"""

import sys
from pathlib import Path

# srcディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from knowledge_search import KnowledgeSearch
from ai_responder import AIResponder


def test_knowledge_search():
    """ベクトル検索のテスト"""
    print("=" * 70)
    print("🔍 テスト1: ベクトル検索")
    print("=" * 70)
    print()
    
    persist_dir = str(Path(__file__).parent / "data" / "vectorstore")
    searcher = KnowledgeSearch(persist_directory=persist_dir)
    
    # テストクエリ
    query = "給与と外注費の違いを説明してください"
    print(f"📝 質問: {query}")
    print()
    
    # マルチクエリ検索
    results = searcher.multi_query_search(query, top_k=10)
    
    print(f"✅ {len(results)}件の資料を発見")
    print()
    
    if results:
        max_score = max(r['score'] for r in results)
        very_high_count = len([r for r in results if r['score'] >= 0.90])
        high_count = len([r for r in results if r['score'] >= 0.85])
        
        print(f"📊 検索結果の評価:")
        print(f"  - 最高スコア: {max_score:.4f}")
        print(f"  - 0.90以上（最高精度）: {very_high_count}件")
        print(f"  - 0.85以上（高精度）: {high_count}件")
        print()
        
        print("🔝 上位3件:")
        for i, result in enumerate(results[:3], 1):
            source = result.get('file_name', '不明')
            score = result['score']
            text_preview = result['text'][:100].replace('\n', ' ') + "..."
            
            print(f"\n【{i}】{source} (スコア: {score:.4f})")
            print(f"    {text_preview}")
        print()
    
    return results


def test_ai_response(search_results):
    """AI回答生成のテスト（2段階処理）"""
    print("=" * 70)
    print("🤖 テスト2: AI回答生成（Perplexity API × 2回）")
    print("=" * 70)
    print()
    
    responder = AIResponder(model="sonar-pro")
    
    # テストクエリ
    query = "給与と外注費の違いを説明してください"
    
    print(f"📝 質問: {query}")
    print()
    
    # モード判定
    mode = responder.select_response_mode(search_results)
    print(f"🎯 選択されたモード: {mode}")
    print()
    
    if mode in ["knowledge_only", "knowledge_primary"]:
        print("✅ ナレッジ優先モード")
        print()
        
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("処理1: 事務所資料の整理（Perplexity API）")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()
        
        # 事務所資料の整理
        knowledge_texts = []
        for result in search_results[:5]:
            knowledge_texts.append(result['text'])
        knowledge_context = "\n\n".join(knowledge_texts)
        
        print(f"📚 事務所資料: {len(search_results[:5])}件を結合")
        print(f"   総文字数: {len(knowledge_context)}文字")
        print()
        
        print("⏳ Perplexity APIで整理中...")
        knowledge_summary = responder._summarize_knowledge_with_perplexity(
            query, knowledge_context
        )
        print("✅ 整理完了")
        print()
        print(f"📋 整理結果（{len(knowledge_summary)}文字）:")
        print("-" * 70)
        print(knowledge_summary)
        print("-" * 70)
        print()
        
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("処理2: 一般的な説明（Perplexity API）")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()
        
        print("⏳ Perplexity APIで検索中...")
        perplexity_data = responder._get_perplexity_search(query)
        print("✅ 検索完了")
        print()
        print(f"📖 検索結果（{len(perplexity_data['content'])}文字）:")
        print("-" * 70)
        print(perplexity_data['content'])
        print("-" * 70)
        print()
        
        if perplexity_data['citations']:
            print("📚 引用リンク:")
            for i, citation in enumerate(perplexity_data['citations'], 1):
                print(f"  [{i}] {citation}")
            print()
        
    else:
        print("⚠️ Perplexityのみモード")
        print()
        
        print("⏳ Perplexity APIで検索中...")
        perplexity_data = responder._get_perplexity_search(query)
        print("✅ 検索完了")
        print()
        print(f"📖 検索結果（{len(perplexity_data['content'])}文字）:")
        print("-" * 70)
        print(perplexity_data['content'])
        print("-" * 70)
        print()


def main():
    print()
    print("=" * 70)
    print("🧪 税務相談AIチャットボット - 統合テスト")
    print("=" * 70)
    print()
    
    try:
        # テスト1: ベクトル検索
        results = test_knowledge_search()
        
        print()
        
        # テスト2: AI回答生成
        test_ai_response(results)
        
        print()
        print("=" * 70)
        print("✅ すべてのテストが完了しました！")
        print("=" * 70)
        print()
        
    except Exception as e:
        print()
        print("=" * 70)
        print(f"❌ テスト中にエラーが発生しました:")
        print(f"   {str(e)}")
        print("=" * 70)
        print()
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
