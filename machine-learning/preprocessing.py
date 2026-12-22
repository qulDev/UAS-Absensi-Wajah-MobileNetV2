"""Crop wajah dari gambar RGB untuk training dan inferensi."""
import cv2
import numpy as np

DETECTOR = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def crop_single_face(rgb):
    height, width = rgb.shape[:2]
    ratio = min(1.0, 800 / max(height, width))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if ratio < 1:
        gray = cv2.resize(gray, None, fx=ratio, fy=ratio, interpolation=cv2.INTER_AREA)
    boxes = DETECTOR.detectMultiScale(gray, 1.1, 5, minSize=(32, 32))
    if len(boxes) != 1:
        return len(boxes), None
    x, y, w, h = (round(value / ratio) for value in boxes[0])
    pad = round(min(w, h) * 0.15)
    return 1, rgb[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad]


def normalize_crop(rgb):
    """Ubah crop RGB uint8 menjadi masukan MobileNetV2 CHW float32."""
    height, width = rgb.shape[:2]
    factor = 232 / min(height, width)
    resized = cv2.resize(rgb, (round(width * factor), round(height * factor)))
    y = (resized.shape[0] - 224) // 2
    x = (resized.shape[1] - 224) // 2
    pixels = resized[y:y + 224, x:x + 224].astype(np.float32) / 255
    return np.ascontiguousarray(((pixels - MEAN) / STD).transpose(2, 0, 1))
