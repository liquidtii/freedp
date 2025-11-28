# -*- coding: utf-8 -*-
import os
import json
from typing import List, Dict, Any, TypedDict, Literal, Type
from pydantic import BaseModel, Field

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END

from .pdfmaker import PDFNoteGenerator



class CornellNote(BaseModel):
    """코넬 노트 필기 방식"""
    title: str = Field(description="노트의 메인 주제")
    cues: List[str] = Field(description="핵심 키워드/질문 목록")
    notes: List[str] = Field(description="주요 필기 내용")
    summary: str = Field(description="1-2문장 요약")

class OutlineNotePoint(BaseModel):
    level: int = Field(description="들여쓰기 수준 (0, 1, 2)")
    text: str = Field(description="항목 텍스트")

class OutlineNote(BaseModel):
    """아웃라인 노트 방식"""
    title: str = Field(description="주제")
    points: List[OutlineNotePoint] = Field(description="계층화된 항목들")

class ChartingNote(BaseModel):
    """차트(비교) 노트 방식"""
    title: str = Field(description="주제")
    headers: List[str] = Field(description="열 제목 목록")
    rows: List[List[str]] = Field(description="데이터 행 목록")



os.environ['OPENAI_API_KEY'] = 'your key'

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)




class GraphState(TypedDict):
    topic: str
    method: Literal['cornell', 'outline', 'charting']
    structured_content: Any
    schema: Type[BaseModel]

def create_generation_node(schema: Type[BaseModel]):
    """콘텐츠 생성 노드 팩토리"""
    def generate_content_node(state: GraphState):
        print(f"--- 1. {schema.__name__} 콘텐츠 생성 중 ---")
        
        # 최신 LangChain 방식: with_structured_output 사용
        structured_llm = llm.with_structured_output(schema)
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", "당신은 요약 전문가입니다. 요청된 형식에 맞춰 내용을 생성하세요."),
            ("human", "주제: {topic}\n방식: {method}")
        ])
        
        result = structured_llm.invoke(prompt.format(topic=state['topic'], method=state['method']))
        return {"structured_content": result, "schema": schema}
        
    return generate_content_node

def generate_high_node(state: GraphState):
    """형광펜 강조 노드"""
    print("--- 2. 중요 내용 강조(Highlight) 중 ---")
    content = state['structured_content']
    schema = state['schema']
    
    # 입력받은 스키마 구조를 유지하며 출력하도록 설정
    structured_llm = llm.with_structured_output(schema)
    
    # Pydantic 객체를 JSON 문자열로 변환
    content_json = content.model_dump_json() if hasattr(content, 'model_dump_json') else str(content)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "당신은 필기 튜터입니다. 입력된 데이터 구조를 그대로 유지하면서, 핵심 단어나 개념에만 마크다운 볼드체(**)를 적용하세요."),
        ("human", "데이터: {content}")
    ])
    
    result = structured_llm.invoke(prompt.format(content=content_json))
    return {"structured_content": result.dict()}




def route_by_method(state: GraphState) -> str:
    return f"generate_{state['method']}"

workflow = StateGraph(GraphState)

# 노드 등록
workflow.add_node("generate_cornell", create_generation_node(CornellNote))
workflow.add_node("generate_outline", create_generation_node(OutlineNote))
workflow.add_node("generate_charting", create_generation_node(ChartingNote))
workflow.add_node("generate_high", generate_high_node)

# 흐름 연결 (라우팅 -> 생성 -> 강조 -> 종료)
workflow.set_conditional_entry_point(
    route_by_method
)

# 모든 생성 노드는 'generate_high'로 연결
workflow.add_edge("generate_cornell", "generate_high")
workflow.add_edge("generate_outline", "generate_high")
workflow.add_edge("generate_charting", "generate_high")

# 강조 후 종료
workflow.add_edge("generate_high", END)

app = workflow.compile()




def run(prompt: str, method: str) -> None:
    FONT_PATH = "온글잎 명숙체.ttf" # 폰트 파일 경로 확인
    OUTPUT_PDF = "final_handwritten_note.pdf"
    
    print(f"\n[시스템 시작] 주제: {prompt} / 방식: {method}")
    
    inputs = {"topic": prompt, "method": method}
    result_state = app.invoke(inputs)
    
    content = result_state['structured_content']
    schema_type = result_state['schema'] 
    
    print("\n[AI] 텍스트 생성 완료")
    print(f"[Data] {content}")
    
    pdf_gen = PDFNoteGenerator(OUTPUT_PDF, font_path=FONT_PATH)
    

    schema_name = method # 'cornell', 'outline', 'charting'
    
    pdf_gen.generate(schema_name, content)
    pdf_gen.save()
        
    print(f"\n✅ 완료! '{OUTPUT_PDF}' 파일이 생성되었습니다.")

# 터미널용
if __name__ == "__main__":
    # 터미널에서 직접 실행 시 테스트
    run("상대성 이론의 기초", "cornell")