import uvicorn
from fastapi import FastAPI
from Controller import router
#0) 

app = FastAPI()
# index.html(file://)에서 호출할 수 있도록 CORS 허용
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run('AppStart:app',host="127.0.0.1", port=8000,reload=True)
    