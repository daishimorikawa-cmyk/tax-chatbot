"""
ベクトルデータベース構築スクリプト

このスクリプトを実行すると、knowledgeフォルダ内の全ファイルを
読み込んでベクトルデータベースを構築します。

使用方法:
    python build_vectordb.py
"""

import os
import sys
from pathlib import Path

# srcディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "src"))

from vectordb import VectorDBBuilder
from knowledge_search import KnowledgeSearch


def progress_callback(current: int, total: int, filename: str):
    """進捗表示用コールバック"""
    percent = (current / total) * 100
    bar_length = 40
    filled = int(bar_length * current / total)
    bar = '█' * filled + '░' * (bar_length - filled)
    
    print(f"\r[{bar}] {percent:.1f}% ({current}/{total}) - {filename[:30]:<30}", end='', flush=True)


def main():
    """メイン処理"""
    print("="*70)
    print("📚 税務相談AIチャットボット - ベクトルデータベース構築")
    print("="*70)
    print()
    
    # パス設定
    project_root = Path(__file__).parent
    knowledge_dir = project_root / "knowledge"
    vectorstore_dir = project_root / "data" / "vectorstore"
    
    # Tesseractのパス（Windowsの場合）
    tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    
    tesseract_path = None
    for path in tesseract_paths:
        if os.path.exists(path):
            tesseract_path = path
            break
    
    if tesseract_path:
        print(f"✅ Tesseract検出: {tesseract_path}")
    else:
        print("⚠️ Tesseractが見つかりません（画像OCRは無効）")
        print("   インストール: https://github.com/UB-Mannheim/tesseract/wiki")
    
    print()
    
    # ディレクトリ確認
    if not knowledge_dir.exists():
        print(f"❌ エラー: knowledgeフォルダが見つかりません")
        print(f"   パス: {knowledge_dir}")
        return
    
    # ファイル数確認
    supported_extensions = {'.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg', '.gif'}
    files = [f for f in knowledge_dir.iterdir() if f.is_file() and f.suffix.lower() in supported_extensions]
    
    if not files:
        print(f"❌ エラー: knowledgeフォルダ内に対応ファイルがありません")
        print(f"   対応形式: {', '.join(supported_extensions)}")
        return
    
    print(f"📁 対象ディレクトリ: {knowledge_dir}")
    print(f"📄 対象ファイル数: {len(files)}")
    print(f"💾 保存先: {vectorstore_dir}")
    print()
    
    # 確認
    response = input("ベクトルデータベースを構築しますか？ (y/n): ")
    if response.lower() not in ['y', 'yes']:
        print("キャンセルしました。")
        return
    
    print()
    print("-"*70)
    print("🔄 ベクトルデータベース構築を開始...")
    print("-"*70)
    print()
    
    try:
        # ベクトルDB構築
        builder = VectorDBBuilder(
            persist_directory=str(vectorstore_dir),
            collection_name="tax_knowledge"
        )
        
        # 既存データの確認
        existing_count = builder.collection.count()
        if existing_count > 0:
            print(f"⚠️ 既存データが {existing_count} チャンク存在します")
            reset_response = input("既存データをリセットしますか？ (y/n): ")
            if reset_response.lower() in ['y', 'yes']:
                builder.reset()
                print("✅ 既存データをリセットしました\n")
        
        # ドキュメント追加
        stats = builder.add_documents(
            knowledge_dir=str(knowledge_dir),
            chunk_size=500,
            overlap=50,
            tesseract_path=tesseract_path,
            progress_callback=progress_callback
        )
        
        print("\n")  # 進捗バーの改行
        print("-"*70)
        print("✅ ベクトルデータベース構築完了！")
        print("-"*70)
        print()
        
        # 結果表示
        print("📊 処理結果:")
        print(f"  総ファイル数: {stats['total_files']}")
        print(f"  ✅ 成功: {stats['success']}")
        print(f"  ❌ 失敗: {stats['failed']}")
        print(f"  📝 総文字数: {stats['total_chars']:,}")
        print(f"  📦 総チャンク数: {stats['total_chunks']}")
        print()
        
        # データベース情報
        db_stats = builder.get_stats()
        print("💾 データベース情報:")
        print(f"  保存先: {db_stats['persist_directory']}")
        print(f"  コレクション名: {db_stats['collection_name']}")
        print(f"  保存チャンク数: {db_stats['total_chunks']}")
        print()
        
        # テスト検索
        print("-"*70)
        print("🔍 テスト検索を実行...")
        print("-"*70)
        print()
        
        searcher = KnowledgeSearch(
            persist_directory=str(vectorstore_dir),
            collection_name="tax_knowledge"
        )
        
        test_query = "消費税について"
        print(f"クエリ: {test_query}")
        print()
        
        results = searcher.search(query=test_query, top_k=3)
        
        if results:
            for idx, result in enumerate(results, 1):
                text_preview = result['text'][:100] + "..." if len(result['text']) > 100 else result['text']
                print(f"【{idx}】 {result['source']} (類似度: {result['score']:.2%})")
                print(f"  {text_preview}")
                print()
        else:
            print("  関連する文書が見つかりませんでした。")
        
        print("="*70)
        print("🎉 全ての処理が完了しました！")
        print("="*70)
        
    except Exception as e:
        print()
        print("="*70)
        print(f"❌ エラーが発生しました:")
        print(f"  {str(e)}")
        print("="*70)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
