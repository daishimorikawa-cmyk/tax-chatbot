"""
ベクトルデータベース構築モジュール

knowledgeフォルダ内の様々な形式のファイルを読み込み、
ChromaDBでベクトルデータベースを構築します。

対応フォーマット:
- PDF (.pdf)
- Word文書 (.docx)
- 画像 (.png, .jpg, .jpeg, .gif) - OCR
- テキスト (.txt)
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging

# Document processing
import PyPDF2
import pdfplumber
from docx import Document
from PIL import Image
import pytesseract

# Vector database
import chromadb
from sentence_transformers import SentenceTransformer

# 日本語対応埋め込みモデル
EMBEDDING_MODEL = "intfloat/multilingual-e5-large"

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentLoader:
    """様々な形式のドキュメントを読み込むクラス"""
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Args:
            tesseract_path: Tesseract実行ファイルのパス（Windowsの場合必要）
        """
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self.supported_extensions = {
            '.pdf': self._load_pdf,
            '.docx': self._load_docx,
            '.txt': self._load_txt,
            '.png': self._load_image,
            '.jpg': self._load_image,
            '.jpeg': self._load_image,
            '.gif': self._load_image,
        }
    
    def _load_pdf(self, file_path: str) -> str:
        """PDFファイルからテキストを抽出"""
        try:
            text_parts = []
            
            # まずpdfplumberで試す（テーブル対応が優れている）
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            
            # 空の場合はPyPDF2で再試行
            if not text_parts:
                with open(file_path, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
            
            text = "\n\n".join(text_parts)
            logger.info(f"✅ PDF読み込み成功: {file_path} ({len(text)}文字)")
            return text
            
        except Exception as e:
            logger.error(f"❌ PDF読み込み失敗: {file_path} - {str(e)}")
            return ""
    
    def _load_docx(self, file_path: str) -> str:
        """Word文書からテキストを抽出"""
        try:
            doc = Document(file_path)
            text_parts = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # テーブルからもテキスト抽出
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
            
            text = "\n\n".join(text_parts)
            logger.info(f"✅ Word文書読み込み成功: {file_path} ({len(text)}文字)")
            return text
            
        except Exception as e:
            logger.error(f"❌ Word文書読み込み失敗: {file_path} - {str(e)}")
            return ""
    
    def _load_txt(self, file_path: str) -> str:
        """テキストファイルを読み込み"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            logger.info(f"✅ テキストファイル読み込み成功: {file_path} ({len(text)}文字)")
            return text
            
        except UnicodeDecodeError:
            # UTF-8で失敗したらShift-JISで試行
            try:
                with open(file_path, 'r', encoding='shift-jis') as f:
                    text = f.read()
                logger.info(f"✅ テキストファイル読み込み成功 (Shift-JIS): {file_path}")
                return text
            except Exception as e:
                logger.error(f"❌ テキストファイル読み込み失敗: {file_path} - {str(e)}")
                return ""
        
        except Exception as e:
            logger.error(f"❌ テキストファイル読み込み失敗: {file_path} - {str(e)}")
            return ""
    
    def _load_image(self, file_path: str) -> str:
        """画像からOCRでテキストを抽出"""
        try:
            image = Image.open(file_path)
            
            # 日本語OCR（日本語+英語）
            text = pytesseract.image_to_string(image, lang='jpn+eng')
            
            if text.strip():
                logger.info(f"✅ 画像OCR成功: {file_path} ({len(text)}文字)")
            else:
                logger.warning(f"⚠️ 画像OCR: テキストなし - {file_path}")
            
            return text
            
        except Exception as e:
            logger.error(f"❌ 画像OCR失敗: {file_path} - {str(e)}")
            return ""
    
    def load_file(self, file_path: str) -> Tuple[str, bool]:
        """
        ファイルを読み込む
        
        Returns:
            Tuple[str, bool]: (抽出テキスト, 成功フラグ)
        """
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext not in self.supported_extensions:
            logger.warning(f"⚠️ 非対応形式: {file_path}")
            return "", False
        
        loader_func = self.supported_extensions[file_ext]
        text = loader_func(file_path)
        
        success = len(text.strip()) > 0
        return text, success


class VectorDBBuilder:
    """ベクトルデータベース構築クラス"""
    
    def __init__(
        self,
        persist_directory: str = "./data/vectorstore",
        collection_name: str = "tax_knowledge",
        embedding_model: str = EMBEDDING_MODEL
    ):
        """
        Args:
            persist_directory: ベクトルDBの保存先
            collection_name: コレクション名
            embedding_model: 埋め込みモデル名
        """
        self.persist_directory = persist_directory
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        
        # 保存先ディレクトリを作成
        os.makedirs(persist_directory, exist_ok=True)
        
        # ChromaDBクライアント初期化（シンプルな方法）
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # 埋め込みモデルのロード
        logger.info(f"📥 埋め込みモデルをロード中: {embedding_model}")
        self.embedding_model = SentenceTransformer(embedding_model)
        logger.info("✅ 埋め込みモデルのロード完了")
        
        # コレクション取得または作成
        try:
            self.collection = self.client.get_collection(name=collection_name)
            logger.info(f"📂 既存コレクションを使用: {collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "税務相談用知識ベース"}
            )
            logger.info(f"🆕 新規コレクションを作成: {collection_name}")
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """
        テキストをチャンクに分割
        
        Args:
            text: 分割するテキスト
            chunk_size: チャンクサイズ（文字数）
            overlap: オーバーラップサイズ（文字数）
        
        Returns:
            チャンクのリスト
        """
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            chunk = text[start:end]
            
            # 空白でない場合のみ追加
            if chunk.strip():
                chunks.append(chunk.strip())
            
            start = end - overlap
        
        return chunks
    
    def get_tax_category(self, file_path: Path) -> str:
        """
        ファイルパスから税目を判定
        ディレクトリ名に基づいてカテゴリを振り分ける
        """
        folder_name = file_path.parent.name
        
        tax_categories = {
            '所得税': '所得税',
            '消費税': '消費税',
            '法人税': '法人税',
            '相続贈与': '相続贈与',
            '総合・複数税目': '総合',
        }
        
        return tax_categories.get(folder_name, 'その他')

    def add_documents(
        self,
        knowledge_dir: str,
        chunk_size: int = 500,
        overlap: int = 50,
        tesseract_path: Optional[str] = None,
        progress_callback: Optional[callable] = None
    ) -> Dict[str, int]:
        """
        知識ベースディレクトリ内（サブフォルダ含む）のドキュメントを読み込んでベクトルDBに追加
        """
        loader = DocumentLoader(tesseract_path=tesseract_path)
        
        # 対象ファイルを再帰的に列挙 (フォルダ構造対応)
        knowledge_path = Path(knowledge_dir)
        files = []
        for ext in loader.supported_extensions.keys():
            files.extend(list(knowledge_path.rglob(f"*{ext}")))
        
        logger.info(f"📁 対象ディレクトリ: {knowledge_dir}")
        logger.info(f"📄 対象ファイル数: {len(files)}")
        
        stats = {
            "total_files": len(files),
            "success": 0,
            "failed": 0,
            "total_chunks": 0,
            "total_chars": 0
        }
        
        all_chunks = []
        all_metadatas = []
        all_ids = []
        chunk_id_counter = 0
        
        for idx, file_path in enumerate(files, 1):
            # 進捗通知
            if progress_callback:
                progress_callback(idx, len(files), file_path.name)
            
            logger.info(f"\n📄 [{idx}/{len(files)}] 処理中: {file_path.relative_to(knowledge_path)}")
            
            # 税目の判定
            tax_category = self.get_tax_category(file_path)
            folder_name = file_path.parent.name
            
            # ファイル読み込み
            text, success = loader.load_file(str(file_path))
            
            if not success or not text.strip():
                stats["failed"] += 1
                continue
            
            stats["success"] += 1
            stats["total_chars"] += len(text)
            
            # チャンク分割
            chunks = self._chunk_text(text, chunk_size=chunk_size, overlap=overlap)
            stats["total_chunks"] += len(chunks)
            
            logger.info(f"  📝 チャンク数: {len(chunks)} ({tax_category})")
            
            # メタデータ作成
            for chunk_idx, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_metadatas.append({
                    "source": file_path.name,
                    "rel_path": str(file_path.relative_to(knowledge_path)),
                    "chunk_id": chunk_idx,
                    "file_type": file_path.suffix.lower()[1:],
                    "tax_category": tax_category,
                    "folder_name": folder_name,
                    "file_name": file_path.name
                })
                all_ids.append(f"doc_{chunk_id_counter}")
                chunk_id_counter += 1
        
        # 全チャンクをまとめてベクトル化＆保存
        if all_chunks:
            logger.info(f"\n🔄 ベクトル化と保存を開始...")
            logger.info(f"  総チャンク数: {len(all_chunks)}")
            
            # バッチサイズを設定（メモリ対策）
            batch_size = 100
            for i in range(0, len(all_chunks), batch_size):
                batch_chunks = all_chunks[i:i + batch_size]
                batch_metadatas = all_metadatas[i:i + batch_size]
                batch_ids = all_ids[i:i + batch_size]
                
                # 埋め込みベクトル生成
                batch_embeddings = self.embedding_model.encode(batch_chunks)
                
                # ChromaDBに追加
                self.collection.add(
                    documents=batch_chunks,
                    metadatas=batch_metadatas,
                    ids=batch_ids,
                    embeddings=batch_embeddings.tolist()
                )
            
            logger.info("✅ ベクトルDB保存完了")
        
        return stats
    
    def get_stats(self) -> Dict:
        """データベースの統計情報を取得"""
        count = self.collection.count()
        return {
            "total_chunks": count,
            "collection_name": self.collection_name,
            "persist_directory": self.persist_directory
        }
    
    def reset(self):
        """データベースをリセット"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "税務相談用知識ベース"}
            )
            logger.info("🔄 コレクションをリセットしました")
        except Exception as e:
            logger.error(f"❌ リセット失敗: {str(e)}")


# ===== 使用例 =====
if __name__ == "__main__":
    # テスト用コード
    import time
    
    def progress_callback(current, total, filename):
        """進捗表示"""
        percent = (current / total) * 100
        print(f"[{percent:.1f}%] {current}/{total} - {filename}")
    
    # Windowsの場合、Tesseractのパスを指定
    tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if not os.path.exists(tesseract_path):
        tesseract_path = None  # インストールされていない場合
    
    # ベクトルDB構築
    builder = VectorDBBuilder(
        persist_directory="./data/vectorstore",
        collection_name="tax_knowledge"
    )
    
    # ドキュメント追加
    stats = builder.add_documents(
        knowledge_dir="./knowledge",
        chunk_size=500,
        overlap=50,
        tesseract_path=tesseract_path,
        progress_callback=progress_callback
    )
    
    # 結果表示
    print("\n" + "="*50)
    print("📊 処理結果")
    print("="*50)
    print(f"総ファイル数: {stats['total_files']}")
    print(f"成功: {stats['success']}")
    print(f"失敗: {stats['failed']}")
    print(f"総文字数: {stats['total_chars']:,}")
    print(f"総チャンク数: {stats['total_chunks']}")
    print("="*50)
    
    db_stats = builder.get_stats()
    print(f"\n💾 データベース情報:")
    print(f"保存先: {db_stats['persist_directory']}")
    print(f"コレクション名: {db_stats['collection_name']}")
    print(f"保存チャンク数: {db_stats['total_chunks']}")
