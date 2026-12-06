import uvicorn
from fastapi import FastAPI, UploadFile
from PIL import Image, ImageOps
import io
import numpy as np
import onnxruntime as ort 
from collections import Counter
#1) 서버 실행 

app = FastAPI()
if __name__ == "__main__":
    uvicorn.run('helmet_search:app',host="127.0.0.1", port=8000,reload=True)


session = ort.InferenceSession("./day25/best.onnx")
model_name = session.get_inputs()[0].name


@app.post("/onnx")
async def onnx(file:UploadFile) : 
    #1) 업로드된 이미지 가져오기
    image_bytes = await file.read()
    #2) RGB 변환 또는 리사이즈
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    img = ImageOps.pad( img, (640, 640), color=(114, 114, 114) )
    #3) 랜서 타입으로 정규화
    img = np.array(img, dtype=np.float32) /255.0  #이미지(H,W,C) # /255.0
    img = np.transpose(img, (2,0,1))      #이미지(C,H,W)
    tensor = np.expand_dims(img,axis=0)   #이미지(N,C,H,W)
    #4) ONNX 추론모드
    pred = session.run(None, {model_name: tensor})[0]
    #5) 반환
    

    # pred.shape == (1, 300, 6) -> 각 행: [x1, y1, x2, y2, conf, class_id]
    # 1) 신뢰도 0.5 초과인 객체의 class_id만 리스트로 추출 (예: [0, 0, 1])
    class_0_count = sum(1 for row in pred[0] if row[4] > 0.5 and int(row[5]) == 0)

    

    return {'안전모 개수': class_0_count}