"""
ベクトルDB処理結果レポート生成
"""

import pickle
from pathlib import Path
import json

# ベクトルDBをロード
vectordb_path = Path("data/vectorstore_simple/vectordb.pkl")

print("📂 ベクトルDBを解析中...")

with open(vectordb_path, 'rb') as f:
    data = pickle.load(f)

chunks = data['chunks']
metadatas = data['metadatas']
embeddings = data['embeddings']
model_name = data['model_name']

# 統計情報を収集
stats = {
    "総チャンク数": len(chunks),
    "ベクトル次元": len(embeddings[0]) if embeddings else 0,
    "モデル名": model_name,
    "総文字数": sum(len(chunk) for chunk in chunks),
    "平均チャンク長": sum(len(chunk) for chunk in chunks) / len(chunks) if chunks else 0,
}

# ファイル別の統計
file_stats = {}
for metadata in metadatas:
    source = metadata['source']
    if source not in file_stats:
        file_stats[source] = {
            "チャンク数": 0,
            "ファイル種別": metadata['file_type']
        }
    file_stats[source]["チャンク数"] += 1

stats["処理ファイル数"] = len(file_stats)

# レポート出力
report_path = Path("data/vectorstore_simple/report.txt")

with open(report_path, 'w', encoding='utf-8') as f:
    f.write("="*70 + "\n")
    f.write("📊 ベクトルデータベース構築結果レポート\n")
    f.write("="*70 + "\n\n")
    
    f.write("## 全体統計\n")
    f.write("-"*70 + "\n")
    for key, value in stats.items():
        if isinstance(value, float):
            f.write(f"{key}: {value:.1f}\n")
        else:
            f.write(f"{key}: {value}\n")
    f.write("\n")
    
    f.write("## ファイル別内訳\n")
    f.write("-"*70 + "\n")
    sorted_files = sorted(file_stats.items(), key=lambda x: x[1]["チャンク数"], reverse=True)
    for idx, (filename, info) in enumerate(sorted_files, 1):
        f.write(f"[{idx:2d}] {filename}\n")
        f.write(f"     チャンク数: {info['チャンク数']}, 種別: {info['ファイル種別']}\n")
    f.write("\n")
    
    f.write("="*70 + "\n")
    f.write("✅ ベクトルデータベースは正常に構築されました！\n")
    f.write("="*70 + "\n")

print(f"✅ レポートを保存しました: {report_path}")
print()
print("="*70)
print("📊 ベクトルデータベース構築結果")
print("="*70)
for key, value in stats.items():
    if isinstance(value, float):
        print(f"{key}: {value:.1f}")
    else:
        print(f"{key}: {value}")
print("="*70)
