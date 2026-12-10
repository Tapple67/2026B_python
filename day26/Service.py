import uvicorn
from fastapi import FastAPI
import onnxruntime as ort # ONNX Runtime
import numpy as np

session = ort.InferenceSession( "./day26/model.onnx")
# pip install  langchain_text_splitters, transformers 설치
from transformers import AutoTokenizer
from langchain_text_splitters import RecursiveCharacterTextSplitter

tokenizer =  AutoTokenizer.from_pretrained('jhgan/ko-sroberta-multitask') # 임베딩 모델과 동일
splitter = RecursiveCharacterTextSplitter(
    chunk_size=300 , chunk_overlap=30, separators=['\n','.',' ','']
)
# 0-1) 토큰나이즈/임베딩/평균풀링
def get_embedding( chunks ) :
    encoded = tokenizer( chunks , padding=True , truncation=True , max_length=128, return_tensors='np' )
    onnx_inputs = {   'input_ids' : encoded['input_ids'].astype( np.int64 ), 'attention_mask': encoded['attention_mask'].astype( np.int64 ) }
    embedding = session.run( None , onnx_inputs )[0]  
    mask_expanded = np.expand_dims( onnx_inputs['attention_mask'] , axis = -1 ).astype( np.float32 )
    sum_embeded = np.sum( embedding * mask_expanded,axis=1)
    sum_mask = np.clip( np.sum( mask_expanded, axis=1 )  , a_min=1e-9 , a_max=None )
    chunk_vectors = sum_embeded / sum_mask 
    return chunk_vectors # 벡터값 반환한다. 

# 0-2) 벡터 DB 연동 , pip install psycopg2-binary pgvector
import psycopg2
from pgvector.psycopg2 import register_vector
DB_CONFIG = {'host':'127.0.0.1', 'port':5433, 'dbname':'mydb', 'user':'root','password':"1234"}

#3)
from langchain_google_genai import ChatGoogleGenerativeAI
# GEMINI_API_KEY =

LLM=ChatGoogleGenerativeAI(
    model = "gemini-3.5-flash-lite",
    google_api_key = GEMINI_API_KEY,
    temperature = 0.0 # 창의성 억제 0으로 하여금 내부 자료만 참고
)

#3.3 RAG 서비스
def rag_gemini(contents) :
    results = search_chunks(contents)
    #2.청크자료 정리
    content_text = ""
    for r in results :
        content_text += f"-[청크 {r['청크번호']} 유사도:{r['유사도']} 원문:{r['원문']}] \n"

    #3. 프롬프트 작성
    prompt_text = f"""아래 참고 문서 만을 근거로 사용자의 질문에 정확하게 답변한다.
    참고문서에 없는 내용은 추축하지 말고 '제공된 문서에서 관련정보를 찾을 수 없습니다. 라고 답변한다.
    [참고 문서]{content_text}
    [질문]{contents} """
    #4 LLM 실행
    response = LLM.invoke(prompt_text)
    answer = response.content[0]['text']
    return {'질문': contents, '답변': answer, '참고문서': results}


#1) 원문 -> 벡터 저장소
def ingest_doc( contents ):
    chunks = splitter.split_text(contents) #1. 청킹
    vectors= get_embedding(chunks)
    conn = psycopg2.connect(**DB_CONFIG)
    register_vector(conn)
    #4. SQL 작성 # DAO: 연결 Conn -> 조작prepared -> 결과 ResultSet
    with conn.cursor() as cur:
        cur.executemany("insert into rag_chunks(chunks_no, content, embedding)values(%s, %s, %s)",
                        [(i+1, chunks[i], vectors[i]) for i in range(len(chunks))] )
        
    conn.commit() # SQL 실행 완료 

    # 5. 벡터 DB 연결 종료 
    conn.close()
    return { "저장건수" : len(chunks) }

#2) 유사도 조합
def search_chunks(contents):
    #0) 질문은 하나라서 2차원 리스트 전달하고 1개만 
    vector = get_embedding([contents])[0]
    #1. conn
    conn = psycopg2.connect(**DB_CONFIG)
    register_vector(conn)
    #2. SQL 조작 < -- > prepared
    with conn.cursor() as cur :
        # cur.execute( SQL, (값) )
        cur.execute(
            """select chunks_no, content, 1- (embedding <=> %s)
            from rag_chunks order by embedding <=> %s limit 3
            """,(vector, vector) 
        )
        

    #3.SQL 결과  < -- > ResultSet
        rows = cur.fetchall()

    #4. 반환
    return[
        {
            '청크번호':row[0],
            '원문':row[1],
            '유사도':row[2]
        } for row in rows ]

#4 파이프라인 만들기
# 프롬포트 -> LLM -> 파싱
#1) 프롬포트 시스템과 질문 구분 하는 템플릿 지원
from langchain_core.prompts import ChatPromptTemplate
#ChatPromptTemplate([('system','AI해야할것'),('human','질문')])
rag_prompt = ChatPromptTemplate.from_messages([
    ("system","아래 참고 문서 만을 근거로 사용자의 [질문]에 정확하게 답변한다. 참고문서에 없는 내용은 추축하지 말고 '제공된 문서에서 관련정보를 찾을 수 없습니다. 라고 답변한다. [참고 문서]{content_text}" ),
    ('human',"{contents}")
])

#2)체인 순서 정하기, 프롬포트 -> LLM -> 파싱
from langchain_core.output_parsers import StrOutputParser
lang_chain = rag_prompt | LLM | StrOutputParser()

def rag_chain(contents):
    results= search_chunks(contents)

    content_text = ""
    for r in results :
        content_text += f"-[청크 {r['청크번호']} 유사도:{r['유사도']} 원문:{r['원문']}] \n"

        #3
    answer = lang_chain.invoke({'content_text':content_text, 'contents': contents})
    return {'질문': contents, '답변': answer, '참고문서': results}

#5) 랭그래프에서 사용할 도구 만들기
from langchain_core.tools import tool # 랭그래프(에이전트) 에서 제공하는

#5-1) 도구1 # LLM이 사용가능하도록 다양한 함수 /기능 제공 / MCP(다른서버 연결)

@tool
def search_rag(contents: str):
    #! 중요 !!! # """LLM 이 해당 tool(도구) 사용해야하는 판단 근거 설명"""
    """사내 규정, 사내 보안 수칙, 교환 및 반품 정책, 배송안내 등 내부 문서를 검색할 때 사용합니다."""
    results = search_chunks(contents)
    content_text = ""
    for r in results :
        if r['유사도'] >= 0.35:
            content_text += f"-[청크 {r['청크번호']} 유사도:{r['유사도']} 원문:{r['원문']}] \n"
    if content_text == "":
        return "제공된 문서에서 관련 정보를 찾을 수 없습니다."
    return content_text

@tool
def shipping_fee(order_amount:int, island):
    """주문 금액(order_amount)과 제주/도서 산간 여부(island)를 받아 최종 배송비 계산 할때 사용합니다."""
    base_free = 0 if order_amount >= 50000 else 3000
    extra_fee = 3000 if island else 0
    return f'총 배송비 {base_free + extra_fee }원(추가비용:{extra_fee}원)'

@tool
def calc_salary(annual_salary: int):
    """연봉(만원 단위 정수, annual_salary)을 받아 예상 실수령 월급을 계산할 때 사용합니다."""
    month = (annual_salary * 10000) / 12
    pay = int(month * 0.9)
    return f"예상 실수령 월급은 약 {pay:,}원입니다.)"


### 여러가지 #tool(함수) 만들어서 LLM 해당 tool 사용해야할 이유/근거 명시 
tools = [search_rag, shipping_fee, calc_salary]
LLM_WITH_TOOLS = LLM.bind_tools(tools)





#5-2 랭그래프 구성 
#* (1) 상태 준비 : 현재 대화 상태 (state/ 여러툴 상태 공유) 받아 LLM 다음 행동 결정하는 노드
from langchain_core.messages import SystemMessage
def agent_node(state):
    sys_msg = SystemMessage(content="""
    사내 규정 및 고객 응대 AI 에이전트 입니다. 
    질문에 답하기위해 필요한 도구 (search_rag, shipping_fee)를 적극 활용하고,
    같은 도구를 반복 호출하지 말고, 검색 결과가 없으면 즉시 찾을 수 없다고 답변하세요.
    문서 검색 결과가 없으면 추측 하지 말고 찾을 수 없다고 답변하세요. """)
    response = LLM_WITH_TOOLS.invoke([sys_msg] + state['messages']) # 시스템 메시지와 누적된 대화내역 함께
    return {"messages" : [response] } # LLM 응답 메세지를 messages 리스트에 추가한다.

#* (2) 상태 배치
from langgraph.graph import StateGraph, MessagesState
workflow = StateGraph(MessagesState) #메시지 상태 구조를 사용하는 랭그래프 워크 플로우 객체 생성
workflow.add_node('agent', agent_node) # agent 라는 이름으로 LLM 판단 하고 상태 그래프 등록

#* (3) 툴 흐름 연결 
from langgraph.prebuilt import ToolNode, tools_condition
workflow.add_node('tools',ToolNode(tools))

from langgraph.graph import START
workflow.add_edge(START,'agent')
workflow.add_conditional_edges('agent', tools_condition)
workflow.add_edge('tools','agent') # tools 노드가 실행 이후 'agent' 순환 연결

#* (4) 실행
agent_graph = workflow.compile() # 정의된 플로우 컴파일

#5-3)랭그래프 서비스 실행 
from langchain_core.messages import HumanMessage
def rag_agent(contents) : 
    #5-2) 에서 정의한 그래프 플로우 사지고 LLM 시작
    #agent_graph
    result = agent_graph.invoke(
        {"messages": [HumanMessage(content=contents)] },
        config={"recursion_limit":15} #에이전트가 툴 사용하는 반복수 제한 5~10
    )
    #에이전트 여러번 실행 가능 하므로 [-1] 마지막의 답변만 반환 
    answer = result['messages'][-1].content
    if isinstance(answer,list):
        answer = answer[0]['text']

    return answer # 에이전트 여러번 실행 가능 하므로 [-1] 마지막의 답변만 반환