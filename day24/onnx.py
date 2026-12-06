#코랩에서 학습한 ONNX 파일 추론하는 FAST API tjqj
#1) 첨부파일 의존성 설치 : pip install python-multipart
# 2) 현재 파이선 버전 확인 :py -0
# 3) 파이썬 호환 버전 맞추기
# 4) ONNX 런타임 의존성 설치
import uvicorn
from fastapi import FastAPI, UploadFile
from PIL import Image
import io
import numpy as np
import onnxruntime as ort 
#1) 서버 실행 
app = FastAPI()
if __name__ == "__main__":
    uvicorn.run('onnx:app',host="127.0.0.1", port=8000,reload=True)

#3) ONNX 파일 가져오기

session = ort.InferenceSession("./day24/convnext_custom.onnx")
model_name = session.get_inputs()[0].name

#2) 업로드 파일 REST
@app.post("/onnx")
async def onnx(file:UploadFile) : 
    #1) 업로드된 이미지 가져오기
    image_bytes = await file.read()
    #2) RGB 변환 또는 리사이즈
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB').resize((32,32))
    #3) 랜서 타입으로 정규화
    img = np.array(img, dtype=np.float32) /255.0  #이미지(H,W,C) # /255.0
    img = np.transpose(img, (2,0,1))      #이미지(C,H,W)
    tensor = np.expand_dims(img,axis=0)   #이미지(N,C,H,W)
    #4) ONNX 추론모드
    pred = session.run(None, {model_name: tensor})[0]
    pred_class = int(np.argmax(pred)) # 가장 큰 확률을 가진 인덱스 반환 
    #5) 반환
    return {'추론결과': pred_class}