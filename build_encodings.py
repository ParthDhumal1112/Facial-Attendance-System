
import os
from utils.encodings import build_encodings, save_encodings

def main():
    root = os.path.dirname(os.path.abspath(__file__))
    known_dir = os.path.join(root, "data", "known")
    enc_path = os.path.join(root, "data", "encodings.pkl")
    print("[INFO] Building encodings from:", known_dir)
    encs, names = build_encodings(known_dir)
    if len(encs) == 0:
        print("[WARN] No encodings generated. Add images to data/known first.")
        return
    save_encodings(encs, names, enc_path)

if __name__ == "__main__":
    main()
