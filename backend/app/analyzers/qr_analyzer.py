import numpy as np
from app.core.utils import clamp

class QRAnalyzer:
    def analyze(self,data:bytes):
        try:
            import cv2
            arr=np.frombuffer(data,np.uint8); img=cv2.imdecode(arr,cv2.IMREAD_COLOR)
            if img is None: raise ValueError('Invalid image')
            detector=cv2.QRCodeDetector(); text,points,_=detector.detectAndDecode(img)
            if not text: return {"score":0.05,"decoded":"","reasons":[{"feature":"qr","impact":"neutral","detail":"No QR payload detected"}],"model_mode":"opencv-qr"}
            is_url=text.lower().startswith(('http://','https://','www.'))
            return {"score":0.12 if is_url else 0.06,"decoded":text,"reasons":[{"feature":"qr_payload","impact":"neutral","detail":"QR payload decoded; URLs are passed to URL analysis"}],"model_mode":"opencv-qr"}
        except Exception as e:
            return {"score":0.05,"decoded":"","reasons":[{"feature":"qr_error","impact":"neutral","detail":f"QR decoding unavailable/failed: {type(e).__name__}"}],"model_mode":"qr-fallback"}
