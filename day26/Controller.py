from fastapi import APIRouter
router = APIRouter() #라우터 객체
from Service import (ingest_doc, rag_agent, rag_chain, search_chunks, rag_gemini)

#4)
@router.post("/chain")
async def search(body: dict) :
    return rag_chain(body['contents'])

#5) 랭그래프
@router.post("/agent")
async def agent(body: dict) :
    return rag_agent(body['contents'])




# 2) 질문 -> 청크 유사도 조회 REST 
@router.post("/search")
async def search( body: dict ) :
    contents = body['contents']
    results = search_chunks( contents )
    return {'질문':contents,'결과':results}

# 3) 질문 -> 청크 유사도 조회 REST -> llm API REST
@router.post("/rag")
async def rag( body: dict ) :
    return rag_gemini(body['contents'])


# 1) 저장
@router.post("/ingest")
async def ingest(body:dict):
    return ingest_doc(body['contents'])

