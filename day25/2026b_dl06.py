
# pip install -U ultralytics

# 0) 코랩에서 첨부파일 받기
from google.colab import files
upload = files.upload()
img = list( upload.keys())[0]

#1) 사전학습 모델 가져오기
from ultralytics import YOLO
model = YOLO('yolo26m.pt') # model = YOLO('버전')

#2) 사전 학습 모델 추론
results = model.predict(source=img, conf= 0.5)
print(results)

#names: 추론가능한 클래스 목록
# save_dir: '/content/runs/detect/predict' 추론 결과 기본폴더

# 3) 추론 결과 확인
result = results[0]
print( '박스 개수',len( result.boxes ))
for box in result.boxes:
  label = result.names[int(box.cls[0])]
  conf = float( box.conf[0] )
  # 박스 바운딩의 좌측상단X좌측상단Y우측하단X우측하단Y 픽셀 좌표
  coords = box.xyxy[0].int().tolist()
  print('라벨', label, conf, coords)

#4) 추론결과 박스 이미지 저장
results[0].save('result1.jpg') # results[0].save( '파일명.jpg')

"""[2] YOLO 사전모델 추론2"""

from google.colab import files
upload = files.upload()
img = list( upload.keys())[0]

# 1) 사전학습 모델 가져오기 , 관절(pose)
from ultralytics import YOLO
model = YOLO('yolo26m-pose.pt')# model = YOLO( '버전' ) # 공식홈페이지 참고

# 2) 사전학습 모델 추론
# model.predict( source=이미지/동영상, conf = 임계값 )
results = model.predict( source=img, conf = 0.5 )
# print( results ) # keypoints 관절 픽셀

# 3) 추론 결과 확인
result = results[0]
print( len( result.keypoints ) ) # 13 개수 확인
# result.keypoints.xy 인덱스와 관절좌표 묶음 반환
for idx, kpts in enumerate( result.keypoints.xy ):
  kpts_int = kpts.int().tolist()
  print( idx, kpts_int )

# 4) 추론 결과 박스 이미지 저장
results[0].save( 'result4.jpg')

import cv2
import numpy as np
from google.colab.patches import cv2_imshow

black_bg = np.zeros_like(result.orig_img)  # 원본과 동일한 크기의 검은색 빈 배경
skeleton_img = result.plot(img=black_bg, boxes=False)  # 박스 없이 관절·뼈대만 렌더링

cv2_imshow(skeleton_img)  # Colab 화면에 결과 출력

"""# [3] YOLO 사전모델 추론3 : 동영상"""

# 동영상 분석이란? 동영상내 프레임 추출하여 프레임(이미지) 분석
from google.colab import files
upload = files.upload()
video = list( upload.keys())[0]
# 1) 사전학습 모델 가져오기
from ultralytics import YOLO
model = YOLO('yolo26m.pt')# model = YOLO( '버전' ) # 공식홈페이지 참고

# 2) OpenCV 활용한 초당프레임 FPS
import cv2
cap = cv2.VideoCapture( video ) # 동영상 캡처 객체
fps = round( cap.get( cv2.CAP_PROP_FPS ) ) # 초당 프레임 수 # 1초당 이미지 개수 뜻
print( fps ) # 30
cap.release() # 캡처객체 안전하게 닫기

# 3) 추론하기
results = model.predict( source=video , conf=0.5 ,
    vid_stride=fps, # 동영상 프레임 간격으로 건너뛰기 읽을지 결정하는 정수
    save=True, # 추론한 동영상 저장
    stream=True) # 한번에 추론이 아닌 스트림(한 프레임) 단위로 처리
print( results )
# 4) 결과
for idx, result in enumerate( results ) : # 동영상은 여러개 이미지 이므로
    print( idx+1 , " 초의 탐지 수: ", len( result.boxes ) )
    for box in result.boxes :
        label = result.names[ int(box.cls[0] ) ]
        conf = float( box.conf[0] )
        coords = box.xyxy[0].int().tolist()
        print( label , conf , coords )
# 동영상 파일은 왼쪽 폴더에 runs -> detect -> predict -> avi



"""#[4] YOLO 사전모델 전이학습"""

#0)
import torch
device = 'cuda' if torch.cuda.is_available() else 'cpu'

#1) tkwjsgkrtmq ahepf
from ultralytics import YOLO
model = YOLO('yolo26m.pt')# model = YOLO( '버전' ) # 공식홈페이지 참고

#2) 추가적인 데이터셋
dataset_yaml = 'construction-ppe.yaml' # 건설현장 12 가지 클래스
#3) 전이학습
results = model.train(
    data = dataset_yaml, # 모델에 추가할 데이터 셋 대입
    epochs = 5,          # 모델 학습
    batch = 16,          # 한번에 처리할 데이터 /이미지 수 단위
    imgsz = 640,         # 학습할 이미지의 해상도
    device = device,     # GPU or CPU사용
    optimizer = 'AdamW',   # 옵티마이저
    lr0 = 0.001,          # 학습률
    patience =10,       # 조기종료(성능이 개선되지 않을 때 최대 수)
    )



"""# [5] YOLO 사전모델 전이학습( 저장한 가중치로 추론 )"""

import torch
device = 'cuda' if torch.cuda.is_available() else 'cpu'
# 0) 코랩에서 첨부파일 받기
from google.colab import files
upload = files.upload()
img = list( upload.keys())[0]

# 1)전이학습한 모델의 가중치 불러오기
from ultralytics import YOLO
model = YOLO('best.pt')

#2)전이학습 한 모델로 추론
helmet_id = [ id for id, name in model.names.items() if name =='helmet'][0]
results = model.predict( source=img , conf=0.5,
                        device=device, imgsz=640, classes=[helmet_id] )
print(results)

#3)
results[0].save('result3.jpg')

"""# [6] YOLO 사전모델 전이학습( 서빙 ONNX )"""

# 1) 전이학습 모델 가중치 가져오기
model = YOLO('best.pt')
# 2) ONNX 타입으로 모델 내보내기
model.export(
    format ='onnx', # 변환할 모델 포멧( ONNX )
    imgsz = 640 , opset=17 , device = 'cpu',
    nms=True # 모델 내부에서 라벨이 겹치는 경우 가장 큰 신뢰도만 남기고 제거

)