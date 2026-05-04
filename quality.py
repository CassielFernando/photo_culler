import cv2
import numpy as np

from loader import load_cv2

_face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
_eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")


# ─── Low-level metrics ────────────────────────────────────────────────────────

def compute_sharpness(img: np.ndarray) -> float:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def compute_exposure(img: np.ndarray) -> float:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    mean = gray.mean()
    std = gray.std()

    if mean < 40:
        brightness = mean / 40
    elif mean > 215:
        brightness = max(0.0, (255 - mean) / 40)
    else:
        brightness = 1.0 - abs(mean - 128) / 90

    if std < 20:
        contrast = std / 20
    elif std > 80:
        contrast = max(0.0, 1.0 - (std - 80) / 80)
    else:
        contrast = 1.0

    return float(0.65 * brightness + 0.35 * contrast)


def compute_noise(img: np.ndarray) -> float:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    return float(max(0.0, 1.0 - np.std(gray - blurred) / 18))


# ─── Face analyzer ────────────────────────────────────────────────────────────

class FaceAnalyzer:
    """Uses OpenCV Haar cascades — no extra dependencies needed."""

    def analyze(self, img: np.ndarray) -> dict:
        h, w = img.shape[:2]
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        faces = _face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50)
        )

        empty = {
            "has_faces": False,
            "face_count": 0,
            "face_size_score": 0.0,
            "face_sharpness_score": 0.0,
            "eyes_open_score": 0.0,
        }

        if len(faces) == 0:
            return empty

        # Use largest face
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])

        face_size_score = float(min((fw * fh) / (w * h) / 0.15, 1.0))

        face_roi = img[fy : fy + fh, fx : fx + fw]
        face_sharpness_score = float(min(compute_sharpness(face_roi) / 900, 1.0))

        # Eye detection: 2 eyes found = fully open, 1 = half, 0 = closed/profile
        face_gray = gray[fy : fy + fh, fx : fx + fw]
        eyes = _eye_cascade.detectMultiScale(face_gray, scaleFactor=1.1, minNeighbors=3)
        eyes_open_score = float(min(len(eyes) / 2.0, 1.0)) if len(eyes) > 0 else 0.15

        return {
            "has_faces": True,
            "face_count": int(len(faces)),
            "face_size_score": face_size_score,
            "face_sharpness_score": face_sharpness_score,
            "eyes_open_score": eyes_open_score,
        }

    def close(self) -> None:
        pass


# ─── Full image analysis ──────────────────────────────────────────────────────

def analyze_image(path: str, face_analyzer: FaceAnalyzer) -> dict | None:
    img = load_cv2(str(path))
    if img is None:
        return None

    h, w = img.shape[:2]
    if w < 100 or h < 100:
        return None

    sharpness = compute_sharpness(img)
    exposure = compute_exposure(img)
    noise = compute_noise(img)
    face_data = face_analyzer.analyze(img)

    sharpness_norm = float(min(sharpness / 2000, 1.0))

    if face_data["has_faces"]:
        score = (
            0.20 * sharpness_norm
            + 0.15 * exposure
            + 0.05 * noise
            + 0.30 * face_data["face_sharpness_score"]
            + 0.15 * face_data["face_size_score"]
            + 0.15 * face_data["eyes_open_score"]
        )
    else:
        score = (
            0.65 * sharpness_norm
            + 0.25 * exposure
            + 0.10 * noise
        )

    return {
        "path": str(path),
        "score": round(score, 4),
        "sharpness": round(sharpness, 1),
        "exposure": round(exposure, 4),
        "noise": round(noise, 4),
        **{k: round(v, 4) if isinstance(v, float) else v for k, v in face_data.items()},
    }
