
import os
import pickle
import cv2
import face_recognition
from typing import List, Tuple
import numpy as np

IMG_EXTS = (".png",".jpg",".jpeg",".bmp",".webp")

def _list_person_dirs(folder: str):
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, d) for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))]

def _list_images(folder: str) -> List[str]:
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(IMG_EXTS)]

def _name_from_path(path: str) -> str:
    base = os.path.basename(path)
    name, _ = os.path.splitext(base)
    return name

def build_encodings(known_root: str) -> Tuple[List[np.ndarray], List[str]]:
    encodings, names = [], []

    # 1) Per-person directories: data/known/Amogh/*.jpg
    person_dirs = _list_person_dirs(known_root)
    for pd in person_dirs:
        person_name = os.path.basename(pd)
        for img_path in _list_images(pd):
            img = cv2.imread(img_path)
            if img is None: 
                print(f"[WARN] Could not read: {img_path}"); 
                continue
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            boxes = face_recognition.face_locations(rgb, model="hog")
            if not boxes:
                print(f"[WARN] No face found: {img_path}"); 
                continue
            encs = face_recognition.face_encodings(rgb, boxes)
            if encs:
                encodings.append(encs[0])
                names.append(person_name)
                print(f"[OK] {person_name}: +1 encoding from {os.path.basename(img_path)}")

    # 2) Flat images: data/known/Amogh.jpg, Bill Gates.png
    for img_path in _list_images(known_root):
        img = cv2.imread(img_path)
        if img is None: 
            print(f"[WARN] Could not read: {img_path}"); 
            continue
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        boxes = face_recognition.face_locations(rgb, model="hog")
        if not boxes:
            print(f"[WARN] No face found: {img_path}"); 
            continue
        encs = face_recognition.face_encodings(rgb, boxes)
        if encs:
            encodings.append(encs[0])
            names.append(_name_from_path(img_path))
            print(f"[OK] {_name_from_path(img_path)}: +1 encoding from {os.path.basename(img_path)}")

    if len(encodings) == 0:
        print("[WARN] No encodings produced. Check your images.")
    return encodings, names

def save_encodings(encodings: List[np.ndarray], names: List[str], out_path: str):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        pickle.dump({"encodings": encodings, "names": names}, f)
    print(f"[OK] Saved encodings -> {out_path}")

def load_encodings(enc_path: str) -> Tuple[List[np.ndarray], List[str]]:
    with open(enc_path, "rb") as f:
        data = pickle.load(f)
    return data["encodings"], data["names"]
