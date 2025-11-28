import os
from typing import List, Dict, Any, TypedDict, Literal
from pydantic import BaseModel, Field
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
import os

class PDFNoteGenerator:
    """
    구조화된 텍스트 데이터를 받아 다양한 필기 방식의 PDF를 생성합니다.
    """
    def __init__(self, output_path, font_path="온글잎 명숙체.ttf", font_name="onglip"):
        self.output_path = output_path
        self.page_width, self.page_height = A4
        self.canvas = canvas.Canvas(output_path, pagesize=A4)
        self.font_name = font_name
        self.margin = 1 * cm
        self.font_size_body = 14
        self.font_size_title = 18
        
        # 폰트 등록
        if not os.path.exists(font_path):
            raise FileNotFoundError(f"폰트 파일을 찾을 수 없습니다: {font_path}")
        pdfmetrics.registerFont(TTFont(font_name, font_path))
        print(f"'{font_name}' 폰트 등록 완료.")

    def _setup_page(self, title):
        """새 페이지를 설정하고 기본 제목을 그립니다."""
        self.canvas.setFont(self.font_name, self.font_size_title)
        self.canvas.drawCentredString(self.page_width / 2, self.page_height - self.margin * 1.5, title)
        # 본문 시작 위치 반환
        return self.page_height - self.margin * 2.5

    def _draw_text_wrapped(self, text, x, y, max_width, line_height):
        """지정된 너비에 맞게 텍스트를 줄바꿈하여 그립니다."""
        self.canvas.setFont(self.font_name, self.font_size_body)
        lines = []
        # 간단한 줄바꿈 로직
        for paragraph in text.split('\n'):
            words = paragraph.split(' ')
            current_line = ""
            for word in words:
                if self.canvas.stringWidth(current_line + word, self.font_name, self.font_size_body) < max_width:
                    current_line += word + " "
                else:
                    lines.append(current_line)
                    current_line = word + " "
            lines.append(current_line)

        # 텍스트 그리기
        current_y = y
        for line in lines:
            if current_y < self.margin: # 페이지 끝에 도달하면 새 페이지
                self.canvas.showPage()
                current_y = self.page_height - self.margin
                self.canvas.setFont(self.font_name, self.font_size_body)
            self.canvas.drawString(x, current_y, line)
            current_y -= line_height
        return current_y 


    def draw_cornell_method(self, content):
        """
        코넬 방식 노트를 그립니다.
        content = {
            'title': '주제',
            'cues': ['키워드1', '키워드2'],
            'notes': '메인 노트... \n줄바꿈 포함',
            'summary': '요약...'
        }
        """
        current_y = self._setup_page(f"코넬 노트: {content.get('title', '제목 없음')}")

        # 레이아웃 선 그리기
        cue_width = self.page_width * 0.3
        notes_x_start = cue_width + 0.5 * cm
        summary_height = self.page_height * 0.2
        
        # 세로선
        self.canvas.line(cue_width, self.margin + summary_height, cue_width, current_y + self.margin)
        # 가로선
        self.canvas.line(self.margin, self.margin + summary_height, self.page_width - self.margin, self.margin + summary_height)
        
        # 1. Notes (메인 노트)
        note_width = self.page_width - notes_x_start - self.margin
        self.canvas.setFont(self.font_name, 10) # Area title
        self.canvas.drawString(notes_x_start, current_y, "Notes (필기란)")
        
        notes_text = '\n\n'.join(content.get('notes', []))
        last_y = self._draw_text_wrapped(
            notes_text,
            notes_x_start, current_y - 20,
            note_width, self.font_size_body * 1.2
        )
        
        # 2. Cues (키워드/단서)
        cue_width_inner = cue_width - self.margin
        self.canvas.setFont(self.font_name, 10)
        self.canvas.drawString(self.margin, current_y, "Cues (단서란)")
        cues_text = '\n\n'.join(content.get('cues', []))
        self._draw_text_wrapped(
            cues_text, 
            self.margin, current_y - 20, 
            cue_width_inner, self.font_size_body * 1.2
        )
        
        # 3. Summary (요약)
        summary_width = self.page_width - 2 * self.margin
        self.canvas.setFont(self.font_name, 10)
        self.canvas.drawString(self.margin, self.margin + summary_height - 15, "Summary (요약란)")
        self._draw_text_wrapped(
            content.get('summary', ''),
            self.margin, self.margin + summary_height - 35,
            summary_width, self.font_size_body * 1.2
        )

    def draw_outline_method(self, content):
        """
        아웃라인 방식 노트를 그립니다.
        content = {
            'title': '주제',
            'points': [
                {'level': 0, 'text': 'I. 메인 아이디어 1'},
                {'level': 1, 'text': 'A. 서브 아이디어'},
                {'level': 2, 'text': '1. 세부 사항'},
                {'level': 0, 'text': 'II. 메인 아이디어 2'}
            ]
        }
        """
        current_y = self._setup_page(f"아웃라인 노트: {content.get('title', '제목 없음')}")
        
        self.canvas.setFont(self.font_name, self.font_size_body)
        line_height = self.font_size_body * 1.4

        for item in content.get('points', []):
            
            if hasattr(item, 'dict'):
                item_obj = item.dict()
            elif hasattr(item, 'model_dump'):
                item_obj = item.model_dump()
            else:
                item_obj = item

            level = item_obj.get('level', 0) if isinstance(item_obj, dict) else getattr(item_obj, 'level', 0)
            text = item_obj.get('text', '') if isinstance(item_obj, dict) else getattr(item_obj, 'text', '')
            
            indent = self.margin + (level * (1 * cm))
            
            # 페이지 확인
            if current_y < self.margin + line_height:
                self.canvas.showPage()
                current_y = self.page_height - self.margin
                self.canvas.setFont(self.font_name, self.font_size_body)

            self.canvas.drawString(indent, current_y, text)
            current_y -= line_height

    def draw_charting_method(self, content):
        """
        차트(비교) 방식 노트를 그립니다.
        content = {
            'title': '주제',
            'headers': ['항목', '장점', '단점'],
            'rows': [
                ['A', '매우 빠름', '비쌈'],
                ['B', '안정적', '초기 설정 복잡']
            ]
        }
        """
        current_y = self._setup_page(f"차트 노트: {content.get('title', '제목 없음')}")
        
        headers = content.get('headers', [])
        rows = content.get('rows', [])
        if not headers:
            return

        col_count = len(headers)
        col_width = (self.page_width - 2 * self.margin) / col_count
        row_height = 1 * cm
        
        
        self.canvas.setFont(self.font_name, self.font_size_body + 2)
        current_x = self.margin
        for header in headers:
            self.canvas.drawCentredString(current_x + col_width / 2, current_y, header)
            current_x += col_width
        
        current_y -= row_height
        
        
        self.canvas.setFont(self.font_name, self.font_size_body)
        for row in rows:
            current_x = self.margin
            if current_y < self.margin + row_height:
                self.canvas.showPage()
                current_y = self.page_height - self.margin
                self.canvas.setFont(self.font_name, self.font_size_body)

            for i, cell in enumerate(row):
                if i < col_count:
                    
                    self.canvas.drawString(current_x + 5, current_y + row_height / 3, cell[:20]) # 20자로 제한
                    current_x += col_width
            
            
            self.canvas.line(self.margin, current_y, self.page_width - self.margin, current_y)
            current_y -= row_height
            
        
        x = self.margin
        for _ in range(col_count + 1):
            self.canvas.line(x, current_y, x, self.page_height - self.margin * 2.5 - row_height)
            x += col_width


    def generate(self, method, content):
        """필기 방식에 맞는 함수를 호출합니다."""
        if method == 'cornell':
            self.draw_cornell_method(content)
        elif method == 'outline':
            self.draw_outline_method(content)
        elif method == 'charting':
            self.draw_charting_method(content)
        else:
            print(f"'{method}' 방식은 아직 지원되지 않습니다.")
            # 기본 텍스트 덤프라도 그릴 수 있음
            
        print(f"'{method}' 방식으로 PDF 생성 중...")

    def save(self):
        """PDF 파일을 저장하고 캔버스를 닫습니다."""
        self.canvas.save()
        print(f"PDF 파일 저장 완료: {self.output_path}")

# 터미널용
if __name__ == "__main__":
    
    # 터미널에서 직접 실행 시 테스트
    FONT_PATH = "온글잎 명숙체.ttf"
    pdf_gen = PDFNoteGenerator('터미미널.pdf', font_path=FONT_PATH)

    pdf_gen.generate('cornell', {
        'title': '테스트 주제',
        'cues': ['키워드1', '키워드2'],
        'notes': '이것은 메인 노트입니다.\n여러 줄로 작성됩니다.',
        'summary': '이것은 요약입니다.'
    })
    pdf_gen.save()