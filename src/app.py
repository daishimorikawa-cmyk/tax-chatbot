"""
森川税理士事務所 税務相談AIチャットボット
Phase D: UI/UX プレミアム・アップグレード
"""
import streamlit as st
from pathlib import Path
import sys
import re
from datetime import datetime

# srcディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent))

import config
from knowledge_search import KnowledgeSearch
from ai_responder import AIResponder
from tax_classifier import classify_tax_category
from guardrails import is_forbidden_question, get_forbidden_response
from pdf_generator import generate_pdf

# ========================================
# サービス・初期化
# ========================================

@st.cache_resource
def get_knowledge_search():
    persist_dir = str(Path(__file__).parent.parent / "data" / "vectorstore_simple")
    return KnowledgeSearch(persist_directory=persist_dir)

@st.cache_resource
def get_ai_responder():
    return AIResponder(model="sonar-pro") # Perplexityの最上位モデルを使用

# ========================================
# UI コンフィグ
# ========================================
st.set_page_config(
    page_title=config.UI_CONFIG["page_title"],
    page_icon=config.UI_CONFIG["page_icon"],
    layout="wide" # Phase D改善: ワイドレイアウト
)

# プレミアムデザインCSS
st.markdown("""
<style>
    .stApp { background-color: #F0F4F8; color: #1A365D; }
    .main-header { 
        background: linear-gradient(135deg, #1A365D 0%, #2A4365 100%); 
        color: white; padding: 2.5rem; border-radius: 16px; margin-bottom: 2rem; 
        box-shadow: 0 10px 25px rgba(26, 54, 93, 0.15); 
    }
    .main-header h1 { margin: 0; font-size: 2.5rem; font-weight: 800; }
    .main-header p { font-size: 1.1rem; opacity: 0.9; margin-top: 0.5rem; }
    
    .chat-container { max-width: 1000px; margin: 0 auto; }
    .chat-message { padding: 1.5rem; margin: 1rem 0; border-radius: 16px; line-height: 1.7; font-size: 1.05rem; }
    .chat-message.user { 
        background-color: #FFFFFF; border-right: 8px solid #3182CE; 
        box-shadow: 0 4px 12px rgba(0,0,0,0.03); 
    }
    .chat-message.assistant { 
        background-color: #FFFFFF; border-left: 8px solid #2C5282; 
        box-shadow: 0 6px 18px rgba(0,0,0,0.05); 
    }
    .role-label { font-weight: 800; font-size: 0.9rem; margin-bottom: 0.8rem; letter-spacing: 0.05em; color: #4A5568; }
    
    .status-box { background: white; padding: 1.2rem; border-radius: 12px; border: 1px solid #E2E8F0; margin-bottom: 1.5rem; }
    .result-badge { 
        display: inline-block; padding: 4px 12px; border-radius: 20px; 
        font-size: 0.8rem; font-weight: 700; margin-right: 8px; margin-bottom: 8px;
    }
    .tax-badge { background-color: #EBF8FF; color: #2B6CB0; border: 1px solid #BEE3F8; }
    .source-badge { background-color: #F0FFF4; color: #2F855A; border: 1px solid #C6F6D5; }
    
    /* 回答本文のスタイル調整 */
    .answer-text h2 { color: #2C5282; border-bottom: 2px solid #E2E8F0; padding-bottom: 0.5rem; margin-top: 2rem; }
    .answer-text h3 { color: #2D3748; margin-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)

# ========================================
# セッション状態の初期化
# ========================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "step" not in st.session_state:
    st.session_state.step = "select_category"
if "selected_category" not in st.session_state:
    st.session_state.selected_category = None

# ========================================
# サイドバー
# ========================================
with st.sidebar:
    st.markdown(f"### 🏢 {config.OFFICE_NAME}")
    st.info(f"代表: {config.OFFICE_OWNER}\n\n📞 {config.OFFICE_PHONE}")
    
    st.markdown("---")
    st.markdown("### 🔍 システム設定")
    search_mode = st.toggle("事務所資料・Web横断検索", value=True)
    
    with st.expander("インデックス統計", expanded=False):
        searcher = get_knowledge_search()
        if searcher:
            stats = searcher.get_stats()
            st.write(f"総チャンク数: {stats['total_chunks']}")
            st.caption(f"DBパス: {stats['db_path']}")
            
    if st.button("🗑️ 会話履歴をクリア", use_container_width=True):
        st.session_state.messages = []
        st.session_state.step = "select_category"
        st.session_state.selected_category = None
        st.rerun()

# ========================================
# メイン画面
# ========================================
st.markdown(f'<div class="main-header"><h1>📊 {config.OFFICE_NAME} 税務AI</h1><p>内部知見と最新法令を瞬時に統合し、専門的な回答を構成します</p></div>', unsafe_allow_html=True)

# 1. カテゴリー選択ステップ
if st.session_state.step == "select_category":
    st.markdown("### どのような内容についてお聞きになりますか？")
    st.markdown("最も近いものを以下から選択してください。")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📚 制度や用語の基本知識\n\n例: インボイス制度、青色申告、給与と外注の違い", use_container_width=True):
            st.session_state.selected_category = "📚 制度や用語の基本知識"
            st.session_state.step = "input_question"
            st.rerun()

        if st.button("📝 手続きの方法\n\n例: 確定申告のやり方、開業届、必要書類", use_container_width=True):
            st.session_state.selected_category = "📝 手続きの方法"
            st.session_state.step = "input_question"
            st.rerun()

    with col2:
        if st.button("⚠️ 注意点・リスク・ペナルティ\n\n例: 税務調査、申告漏れ、やってはいけないこと", use_container_width=True):
            st.session_state.selected_category = "⚠️ 注意点・リスク・ペナルティ"
            st.session_state.step = "input_question"
            st.rerun()
            
        if st.button("❓ その他・複合的な質問\n\n例: 上記に当てはまらない、または複数の内容", use_container_width=True):
            st.session_state.selected_category = "❓ その他・複合的な質問"
            st.session_state.step = "input_question"
            st.rerun()

    st.info("""
ℹ️ **このチャットボットで回答できること**

✅ 税務制度や用語の基本的な説明
✅ 手続きの一般的な流れ
✅ 必要書類のリスト
✅ 期限や基準額

❌ **回答できないこと**

❌ 具体的な税額の計算
❌ 個別ケースの判断
❌ 税務署への対応方法

これらは専門家による個別相談が必要です。
""")

# 2. 質問入力ステップ
elif st.session_state.step == "input_question":
    st.info(f"選択中: **{st.session_state.selected_category}**")
    
    with st.container():
        user_input = st.text_area("具体的なご質問を入力してください", placeholder="例: 個人事業主がインボイス制度に登録するメリットと具体的な手続きを教えてください", height=150)
        
        col_back, col_submit = st.columns([1, 4])
        with col_back:
            if st.button("⬅️ 戻る", use_container_width=True):
                st.session_state.step = "select_category"
                st.session_state.selected_category = None
                st.rerun()
        with col_submit:
            submit = st.button("🚀 質問を送信する", use_container_width=True)

    if submit and user_input:
        st.session_state.messages.append({"role": "user", "content": user_input, "category": st.session_state.selected_category})
        st.session_state.step = "processing"
        st.rerun()

# 3. 処理中 & 結果表示
elif st.session_state.step == "processing":
    user_question = st.session_state.messages[-1]["content"]
    selected_cat = st.session_state.messages[-1].get("category")
    
    # ★ ガードレールチェック: 回答してはいけない質問か判定
    is_forbidden, reason = is_forbidden_question(user_question)
    if is_forbidden:
        response = get_forbidden_response(reason)
        st.session_state.messages.append({
            "role": "assistant",
            "content": response,
            "is_html": False
        })
        st.session_state.step = "result"
        st.rerun()
    
    with st.status("💎 専門的知見を収集中...", expanded=True) as status:
        # 1. 質問分析
        detected_categories = classify_tax_category(user_question)
        st.write(f"🎯 質問の焦点: **{', '.join(detected_categories)}**")
        
        # 2. 事務所資料のスマート・マルチクエリ検索
        st.write("📚 事務所内部ナレッジを多角的に探索中...")
        searcher = get_knowledge_search()
        
        # マルチクエリ検索を実行（top_k=10に拡大、min_score=0.3で広めに取得）
        search_results = searcher.multi_query_search(user_question, top_k=10)
        
        if search_results:
            max_score = max(r['score'] for r in search_results)
            very_high_score_count = len([r for r in search_results if r['score'] >= 0.90])  # 最高精度
            high_score_count = len([r for r in search_results if r['score'] >= 0.85])  # 高精度
            mid_score_count = len([r for r in search_results if r['score'] >= 0.80])  # 中精度
            
            # モード判定（ai_responder.pyと同じロジック - 超厳格版）
            if max_score >= 0.90 and very_high_score_count >= 2:
                mode = "knowledge_only"
                mode_label = "✅ 事務所の専門資料に基づく詳細回答"
                mode_description = "最高精度の一致が複数あります。事務所の専門知見を詳しく展開し、Web情報で補完します。（1,500〜2,200文字）"
                mode_color = "success"
            elif max_score >= 0.85 and high_score_count >= 1:
                mode = "knowledge_primary"
                mode_label = "✅ 事務所資料に基づく詳細回答"
                mode_description = "高精度の一致があります。事務所資料を詳しく展開し、Web情報で補完します。（1,500〜2,200文字）"
                mode_color = "success"  # info → success に変更
            else:
                mode = "perplexity_only"
                mode_label = "⚠️ 一般的な情報で回答（事務所資料なし）"
                mode_description = f"スコアが0.85未満のため、事務所資料は使用しません。一般的な税務知識で簡潔に回答し、個別相談へ誘導します。"
                mode_color = "warning"
            
            # 検索結果サマリーの表示
            st.write(f"✅ 検索完了: {len(search_results)}件ヒット")
            
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            # 【必須】スコア詳細を目立つ形で表示
            # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
            st.info(f"""
📊 **検索結果**
- **質問:** {user_question}
- **ヒット件数:** {len(search_results)}件
- **最高スコア:** {max_score:.4f}
- **0.90以上（最高精度）:** {very_high_score_count}件
- **0.85以上（高精度）:** {high_score_count}件
- **0.80以上（中精度）:** {mid_score_count}件
- **選択モード:** `{mode}`
""")
            
            # 上位5件の詳細を展開可能で表示
            with st.expander("🔍 検索詳細（上位5件）", expanded=False):
                for i, result in enumerate(search_results[:5], 1):
                    score = result['score']
                    source = result.get('file_name', result.get('metadata', {}).get('source', '不明'))
                    text_preview = result['text'][:100].replace('\n', ' ') + "..."
                    
                    # スコアで色分けアイコン（2段階表示）
                    if score >= 0.90:
                        icon = "🟢🟢"
                        score_label = "最高精度"
                    elif score >= 0.85:
                        icon = "🟢"
                        score_label = "高精度"
                    elif score >= 0.80:
                        icon = "🟡"
                        score_label = "中精度"
                    elif score >= 0.70:
                        icon = "🟠"
                        score_label = "低精度"
                    else:
                        icon = "🔴"
                        score_label = "関連性低"
                    
                    st.markdown(f"""
**{icon} 第{i}位: スコア {score:.4f}** ({score_label})
- **資料:** {source}
- **内容:** {text_preview}
""")
                    st.divider()
            
            # モード判定結果を分かりやすく表示
            if mode_color == "success":
                st.success(f"**{mode_label}**\n\n{mode_description}")
            elif mode_color == "info":
                st.info(f"**{mode_label}**\n\n{mode_description}")
            else:
                st.warning(f"**{mode_label}**\n\n{mode_description}")
            
            # --- 全件デバッグ情報（展開可能） ---
            with st.expander("🔎 全検索結果（上位10件・デバッグ用）", expanded=False):
                st.write(f"**検索クエリ:** {user_question}")
                st.write(f"**ヒット数:** {len(search_results)}件")
                st.write(f"**判定モード:** {mode}")
                st.write("")
                
                # 上位10件を表示
                for i, result in enumerate(search_results[:10], 1):
                    score = result['score']
                    source = result.get('file_name', result.get('metadata', {}).get('source', '不明'))
                    text_preview = result['text'][:100].replace('\n', ' ') + "..."
                    
                    # スコアに応じた色分け絵文字（超厳格基準）
                    if score >= 0.90:
                        score_color = "🟢"
                        score_label = "最高精度"
                    elif score >= 0.85:
                        score_color = "🟡"
                        score_label = "高精度"
                    elif score >= 0.80:
                        score_color = "🟠"
                        score_label = "中精度"
                    else:
                        score_color = "🔴"
                        score_label = "低精度・関連性低"
                    
                    st.markdown(f"""
**第{i}位** {score_color} スコア: **{score:.4f}** ({score_label})

- **資料名:** {source}
- **内容プレビュー:**  
  {text_preview}

---
""")
            
            status.update(label=f"✅ 分析完了 ({mode_label})", state="complete")
        else:
            st.write("⚠️ 事務所ナレッジに関連する情報が見つかりませんでした。一般的な知識で構成します。")
            status.update(label="✅ 分析完了（ナレッジなし）", state="complete")

    # 4. 統合回答生成 (Perplexity sonar-pro)
    ai = get_ai_responder()
    with st.spinner("✍️ 専門的な知見と最新情報を統合して回答を作成中..."):
        try:
            response_data = ai.generate_response(
                user_question=user_question,
                search_results=search_results,
                q_category_label=selected_cat
            )
            
            # レスポンス形式に応じて表示を構築
            mode = response_data['mode']
            
            if mode == 'knowledge_primary':
                # ナレッジ優先モード: 事務所資料とPerplexityを別々に表示
                
                # 1. 事務所資料セクション（Perplexityで整理されたもの）
                knowledge_section = f"""
## 📋 事務所の判断基準と実務ポイント

{response_data['knowledge_summary']}
"""
                
                # 2. Perplexityセクション（そのまま全文表示）
                perplexity_section = f"""

━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📖 一般的な説明と税務上の扱い

{response_data['perplexity_response']}
"""
                
                # 3. 引用リンクセクション
                citations_section = ""
                if response_data.get('citations'):
                    citations_section = "\n\n━━━━━━━━━━━━━━━━━━━━━━\n\n### 📚 参照した情報源\n\n"
                    for i, citation in enumerate(response_data['citations'][:5], 1):
                        citations_section += f"{i}. [{citation}]({citation})\n"
                
                # 4. 個別相談案内
                consultation_section = f"""

━━━━━━━━━━━━━━━━━━━━━━

### 📞 個別相談のご案内

この回答は一般的な情報提供です。お客様の具体的な状況に応じた正確な判断のため、当事務所までご相談ください。

- 📞 **電話**: {config.OFFICE_PHONE}
- 📧 **メール**: info@morikawa-tax.jp
- **初回相談（30分）は無料です**
"""
                
                # 全体を結合
                ai_answer = knowledge_section + perplexity_section + citations_section + consultation_section
                
            else:
                # Perplexityのみモード
                perplexity_section = f"""
{response_data['perplexity_response']}
"""
                
                # 引用リンクセクション
                citations_section = ""
                if response_data.get('citations'):
                    citations_section = "\n\n━━━━━━━━━━━━━━━━━━━━━━\n\n### 📚 参照した情報源\n\n"
                    for i, citation in enumerate(response_data['citations'][:5], 1):
                        citations_section += f"{i}. [{citation}]({citation})\n"
                
                # 個別相談案内
                consultation_section = f"""

━━━━━━━━━━━━━━━━━━━━━━

### 📞 個別相談のご案内

この回答は一般的な情報提供です。お客様の具体的な状況に応じた正確な判断のため、当事務所までご相談ください。

- 📞 **電話**: {config.OFFICE_PHONE}
- 📧 **メール**: info@morikawa-tax.jp
- **初回相談（30分）は無料です**
"""
                
                ai_answer = perplexity_section + citations_section + consultation_section
            
            # ソースバッジの作成
            badges_html = '<div style="margin-top: 2rem;">'
            badges_html += f'<span class="result-badge tax-badge">🔍 分析対象: {", ".join(detected_categories)}</span>'
            
            if search_results:
                max_score = max(r['score'] for r in search_results)
                very_high_score_count = len([r for r in search_results if r['score'] >= 0.90])
                high_score_count = len([r for r in search_results if r['score'] >= 0.85])
                
                # モード判定に基づいたバッジ表示（超厳格版）
                if max_score >= 0.90 and very_high_score_count >= 2:
                    badges_html += '<span class="result-badge source-badge">✅ 事務所専門資料 + 一般説明</span>'
                elif max_score >= 0.85 and high_score_count >= 1:
                    badges_html += '<span class="result-badge source-badge">💡 事務所資料 + 一般説明</span>'
                else:
                    badges_html += '<span class="result-badge source-badge">⚠️ 一般的知識のみ（事務所資料なし）</span>'
            
            badges_html += '<span class="result-badge source-badge">🏛️ 国税庁・財務省ソース 参照</span>'
            badges_html += '</div>'

            full_response = f"{ai_answer}\n{badges_html}"
            
            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response,
                "is_html": True
            })
            st.session_state.step = "result"
            st.rerun()
            
        except Exception as e:
            st.error(f"回答生成中に予期せぬエラーが発生しました: {str(e)}")
            st.session_state.step = "input_question"

# 4. 結果表示ステップ
elif st.session_state.step == "result":
    # 履歴を表示
    for idx, m in enumerate(st.session_state.messages):
        role_class = "user" if m["role"] == "user" else "assistant"
        label = "👤 お客様のご質問" if m["role"] == "user" else "🤖 AI税理士の回答"
        with st.container():
            st.markdown(f'<div class="chat-message {role_class}"><div class="role-label">{label}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="answer-text">{m["content"]}</div>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
            
            # アシスタントの回答の後にPDF保存ボタンを追加
            if m["role"] == "assistant":
                st.markdown("---")
                
                # 対応する質問を取得
                user_question = ""
                user_category = ""
                if idx > 0 and st.session_state.messages[idx-1]["role"] == "user":
                    user_question = st.session_state.messages[idx-1]["content"]
                    user_category = st.session_state.messages[idx-1].get("category", "")
                
                # PDF保存ボタン
                pdf_button_key = f"pdf_button_{idx}"
                if st.button("📄 この回答をPDFで保存", key=pdf_button_key, use_container_width=True):
                    try:
                        # PDF生成
                        pdf_buffer = generate_pdf(
                            question=user_question,
                            category=user_category,
                            answer=m["content"],
                            timestamp=datetime.now().strftime("%Y年%m月%d日 %H:%M")
                        )
                        
                        # ダウンロードボタンを表示
                        st.download_button(
                            label="💾 PDFをダウンロード",
                            data=pdf_buffer,
                            file_name=f"税務相談_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                            mime="application/pdf",
                            key=f"download_{idx}",
                            use_container_width=True
                        )
                        st.success("✅ PDFを生成しました。ダウンロードボタンをクリックしてください。")
                    except Exception as e:
                        st.error(f"PDF生成エラー: {str(e)}")
            
    st.markdown("---")
    if st.button("🔄 新しい質問をする", use_container_width=True, type="primary"):
        st.session_state.step = "select_category"
        st.session_state.selected_category = None
        # 履歴をクリアするかどうかは要件次第だが、UIを戻す
        st.rerun()

# フッター
st.markdown("---")
st.caption(f"© 2026 {config.OFFICE_NAME} | 免責事項: 本AIの回答は情報提供を目的としており、個別具体的な税務判断については当事務所へ直接ご相談ください。")
