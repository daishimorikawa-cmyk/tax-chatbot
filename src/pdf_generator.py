"""
PDF生成モジュール

税務相談AIチャットボットの回答をPDFに変換します。
"""

import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib import colors
import re


def register_japanese_font():
    """日本語フォントを登録"""
    try:
        # ゴシック体を登録
        pdfmetrics.registerFont(UnicodeCIDFont('HeiseiKakuGo-W5'))
        return 'HeiseiKakuGo-W5'
    except:
        try:
            # Windowsの場合
            pdfmetrics.registerFont(TTFont('Japanese', 'C:/Windows/Fonts/msgothic.ttc'))
            return 'Japanese'
        except:
            # フォールバック
            return 'Helvetica'


def remove_markdown(text):
    """Markdown記法を削除してプレーンテキストに変換"""
    # 太字
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # リンク
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    # 見出し
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # 区切り線
    text = re.sub(r'━+', '-' * 50, text)
    
    return text


def wrap_text(text, canvas_obj, font_name, font_size, max_width):
    """テキストを指定幅で折り返し"""
    lines = []
    for paragraph in text.split('\n'):
        if not paragraph.strip():
            lines.append('')
            continue
            
        words = paragraph
        current_line = ''
        
        for char in words:
            test_line = current_line + char
            canvas_obj.setFont(font_name, font_size)
            width = canvas_obj.stringWidth(test_line, font_name, font_size)
            
            if width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = char
        
        if current_line:
            lines.append(current_line)
    
    return lines


def generate_pdf(question, category, answer, timestamp=None):
    """
    回答をPDFに変換
    
    Args:
        question: 質問内容
        category: カテゴリー
        answer: 回答内容
        timestamp: タイムスタンプ（省略時は現在時刻）
    
    Returns:
        BytesIO: PDF データ
    """
    buffer = io.BytesIO()
    
    # タイムスタンプ
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y年%m月%d日 %H:%M")
    
    # PDF作成
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    # 日本語フォント登録
    font_name = register_japanese_font()
    
    # ページ設定
    margin_left = 20 * mm
    margin_right = 20 * mm
    margin_top = 20 * mm
    current_y = height - margin_top
    line_height = 5 * mm
    max_width = width - margin_left - margin_right
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # ヘッダー
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    c.setFont(font_name, 16)
    c.drawString(margin_left, current_y, "森川税理士事務所")
    current_y -= line_height * 1.5
    
    c.setFont(font_name, 12)
    c.drawString(margin_left, current_y, "AI税務アシスタント 回答書")
    current_y -= line_height * 2
    
    # 区切り線
    c.line(margin_left, current_y, width - margin_right, current_y)
    current_y -= line_height * 1.5
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 日時とカテゴリー
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    c.setFont(font_name, 10)
    c.drawString(margin_left, current_y, f"日時: {timestamp}")
    current_y -= line_height
    
    if category:
        c.drawString(margin_left, current_y, f"カテゴリー: {category}")
        current_y -= line_height * 1.5
    else:
        current_y -= line_height
    
    # 区切り線
    c.line(margin_left, current_y, width - margin_right, current_y)
    current_y -= line_height * 1.5
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 質問
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    c.setFont(font_name, 11)
    c.drawString(margin_left, current_y, "質問:")
    current_y -= line_height * 1.2
    
    c.setFont(font_name, 10)
    question_lines = wrap_text(question, c, font_name, 10, max_width - 10*mm)
    for line in question_lines:
        if current_y < 30 * mm:
            c.showPage()
            current_y = height - margin_top
            c.setFont(font_name, 10)
        c.drawString(margin_left + 5*mm, current_y, line)
        current_y -= line_height
    
    current_y -= line_height * 0.5
    
    # 区切り線
    c.line(margin_left, current_y, width - margin_right, current_y)
    current_y -= line_height * 1.5
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 回答
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    c.setFont(font_name, 11)
    c.drawString(margin_left, current_y, "回答:")
    current_y -= line_height * 1.2
    
    # Markdownを削除
    answer_text = remove_markdown(answer)
    
    # HTMLタグを削除（バッジなど）
    answer_text = re.sub(r'<[^>]+>', '', answer_text)
    
    c.setFont(font_name, 9)
    answer_lines = wrap_text(answer_text, c, font_name, 9, max_width - 10*mm)
    for line in answer_lines:
        if current_y < 30 * mm:
            c.showPage()
            current_y = height - margin_top
            c.setFont(font_name, 9)
        c.drawString(margin_left + 5*mm, current_y, line)
        current_y -= line_height * 0.9
    
    current_y -= line_height * 0.5
    
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # フッター（免責事項）
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    if current_y < 60 * mm:
        c.showPage()
        current_y = height - margin_top
    
    # 区切り線
    c.line(margin_left, current_y, width - margin_right, current_y)
    current_y -= line_height * 1.5
    
    c.setFont(font_name, 9)
    c.setFillColor(colors.grey)
    
    footer_text = """※ この回答は一般的な情報提供です。
個別具体的な判断については、当事務所までご相談ください。

森川税理士事務所
TEL: 082-258-5512
Email: info@morikawa-tax.jp
初回相談（30分）は無料です"""
    
    for line in footer_text.split('\n'):
        if current_y < 20 * mm:
            c.showPage()
            current_y = height - margin_top
            c.setFont(font_name, 9)
            c.setFillColor(colors.grey)
        c.drawString(margin_left, current_y, line)
        current_y -= line_height * 0.8
    
    # PDF保存
    c.save()
    buffer.seek(0)
    return buffer
