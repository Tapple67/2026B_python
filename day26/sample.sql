CREATE EXTENSION if not EXISTS vector;

#2) 벡터 저장할 테이블 생성
CREATE Table if not exists rag_chunks(
    id SERIAL PRIMARY KEY, -- SERIAL <--> autoincrement
    chunks_no int, -- 청크번호
    content text,  -- 원문
    embedding vector(768) -- vector(차원) = 임베딩 모델의 출력 차원수

);

#3
SELECT * FROM rag_chunks;