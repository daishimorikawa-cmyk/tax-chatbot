"""
ベクトルデータベース構築スクリプト - 究極品質版 (Phase A)
チャンクサイズの拡大、高度なメタデータ抽出、税目別タグ付けを実装。
"""

import os
import sys
import pickle
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging
from datetime import datetime

# Document processing
try:
    import pdfplumber
except:
    pdfplumber = None

try:
    from docx import Document as DocxDocument
except:
    DocxDocument = None

try:
    import PyPDF2
except:
    PyPDF2 = None

# Embeddings
from sentence_transformers import SentenceTransformer
import numpy as np

# ログ設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# === 年度・キーワード抽出ロジック ===

def extract_year_from_filename(filename: str) -> str:
    """ファイル名から年度・年号を抽出"""
    patterns = [
        r'[HR](\d{1,2})年',          # H30年、R01年
        r'平成(\d{1,2})年',          # 平成30年
        r'令和(\d{1,2})年',          # 令和元年
        r'(\d{4})年',                # 2026年
    ]
    for pattern in patterns:
        match = re.search(pattern, filename)
        if match: return match.group(0)
    return "年度不明"

def extract_keywords_from_content(content: str, max_keywords: int = 10) -> list:
    """内容から税務重要キーワードを抽出"""
    important_terms = [
        '確定申告', '青色申告', 'e-Tax', 'インボイス', '適格請求書',
        '消費税', '所得税', '法人税', '相続税', '贈与税',
        '控除', '特例', '免税', '課税', '非課税',
        '申告期限', '納付期限', '提出期限',
        '役員報酬', '給与', '外注費', '必要経費',
        '減価償却', '繰越欠損金', '税額控除',
        '基礎控除', '配偶者控除', '扶養控除'
    ]
    found = []
    for term in important_terms:
        if term in content:
            found.append(term)
            if len(found) >= max_keywords: break
    return found

def get_tax_category(file_path: Path) -> str:
    """フォルダ名から税目を判定"""
    folder_name = file_path.parent.name
    tax_categories = {
        '所得税': '所得税',
        '消費税': '消費税',
        '法人税': '法人税',
        '相続贈与': '相続贈与',
        '総合・複数税目': '総合',
    }
    return tax_categories.get(folder_name, 'その他')

# === 高度なテキスト分割 ===

def chunk_text_optimized(text: str, chunk_size: int = 1500, overlap: int = 300) -> List[str]:
    """
    高品質なチャンク分割 (1500文字)
    文脈を維持しつつ、情報の欠落を防ぐ
    """
    chunks = []
    # 簡易的なRecursiveCharacterTextSplitterの実装
    # まず段落で分割
    paragraphs = text.split("\n\n")
    current_chunk = ""
    
    for p in paragraphs:
        if len(current_chunk) + len(p) < chunk_size:
            current_chunk += p + "\n\n"
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            # オーバラップとして前のチャンクの末尾を少し入れる
            overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else ""
            current_chunk = overlap_text + p + "\n\n"
            
    if current_chunk:
        chunks.append(current_chunk.strip())
        
    return chunks

# === ドキュメント読み込み ===

def load_document(file_path: Path) -> str:
    """PDF/Docx/Txtからテキストを抽出"""
    ext = file_path.suffix.lower()
    try:
        if ext == '.pdf':
            text = ""
            # 重いファイル対策
            try:
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    if len(reader.pages) > 100:
                        logger.warning(f"  {file_path.name} is large ({len(reader.pages)}p). Fast mode.")
                        return "\n\n".join([p.extract_text() for p in reader.pages if p.extract_text()])
            except: pass
            
            if pdfplumber:
                try:
                    with pdfplumber.open(str(file_path)) as pdf:
                        text = "\n\n".join([p.extract_text() for p in pdf.pages if p.extract_text()])
                except: pass
            
            if not text.strip() and PyPDF2:
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    text = "\n\n".join([p.extract_text() for p in reader.pages if p.extract_text()])
            return text
        elif ext == '.docx' and DocxDocument:
            doc = DocxDocument(str(file_path))
            return "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])
        elif ext == '.txt':
            for enc in ['utf-8', 'shift-jis']:
                try:
                    with open(file_path, 'r', encoding=enc) as f: return f.read()
                except: continue
        return ""
    except Exception as e:
        logger.error(f"Error loading {file_path.name}: {str(e)}")
        return ""

def main():
    print("="*80)
    print("🚀 税務相談AI - 高品質ベクトルDB再構築 (Phase A Optimized)")
    print("="*80)
    
    knowledge_dir = Path("knowledge")
    output_dir = Path("data/vectorstore")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    files = []
    for ext in {'.pdf', '.docx', '.txt'}:
        files.extend(list(knowledge_dir.rglob(f"*{ext}")))
    
    print(f"📄 対象ファイル数: {len(files)}")
    print("📥 埋め込みモデルをロード中...")
    model = SentenceTransformer("intfloat/multilingual-e5-large")
    
    all_chunks = []
    all_metadatas = []
    
    print("\n🔄 ファイルを解析してチャンク化中...")
    for idx, file_path in enumerate(files, 1):
        rel_path = file_path.relative_to(knowledge_dir)
        tax_cat = get_tax_category(file_path)
        year_info = extract_year_from_filename(file_path.name)
        
        content = load_document(file_path)
        if not content.strip(): continue
        
        keywords = extract_keywords_from_content(content)
        
        # 改善版チャンク作成 (1500文字)
        chunks = chunk_text_optimized(content, chunk_size=1500, overlap=300)
        logger.info(f"  [{idx}/{len(files)}] {rel_path} -> {len(chunks)} chunks ({tax_cat})")
        
        for c_idx, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_metadatas.append({
                "source": file_path.name,
                "rel_path": str(rel_path),
                "tax_category": tax_cat,
                "year_info": year_info,
                "keywords": ",".join(keywords),
                "file_name": file_path.name,
                "chunk_id": f"{file_path.stem}_{c_idx}"
            })
    
    if not all_chunks:
        print("❌ チャンクが生成されませんでした")
        return
    
    print(f"\n🔄 全 {len(all_chunks)} チャンクをベクトル化中...")
    embeddings = model.encode(all_chunks, show_progress_bar=True, batch_size=16)
    
    data = {
        "chunks": all_chunks,
        "metadatas": all_metadatas,
        "embeddings": embeddings.tolist(),
        "created_at": datetime.now().isoformat(),
        "config": {"chunk_size": 1500, "overlap": 300}
    }
    
    output_file = output_dir / "vectordb.pkl"
    with open(output_file, 'wb') as f:
        pickle.dump(data, f)
    
    print(f"\n✅ 構築完了！ 保存先: {output_file}")
    print(f"📊 総チャンク数: {len(all_chunks)}")

if __name__ == "__main__":
    main()
