import os, time
import cv2
import yaml
import numpy as np
import face_recognition
import requests

from utils.encodings import load_encodings
from utils.attendance import mark_attendance as mark_attendance_csv
from utils.liveness import BlinkLiveness

# NEW: DB imports
from utils.attendance_db import init_db, is_db_enabled, mark_attendance_db

# Process every Nth frame
PROCESS_EVERY = 1


def load_config(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def notify_slack(webhook: str, text: str):
    if not webhook:
        return
    try:
        requests.post(webhook, json={"text": text}, timeout=2)
    except Exception:
        pass


def iou(a, b):
    # a,b: (l,t,r,b) in original frame coords
    ax1, ay1, ax2, ay2 = a[0], a[1], a[2], a[3]
    bx1, by1, bx2, by2 = b[0], b[1], b[2], b[3]
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    iw = max(0, inter_x2 - inter_x1)
    ih = max(0, inter_y2 - inter_y1)
    inter = iw * ih
    area_a = max(0, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(0, (bx2 - bx1) * (by2 - by1))
    union = area_a + area_b - inter + 1e-6
    return inter / union


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    cfg = load_config(os.path.join(root, "config.yaml"))

    threshold = float(cfg.get("threshold", 0.55))
    model = cfg.get("model", "hog")
    cam_idx = int(cfg.get("camera_index", 0))
    resize_ratio = float(cfg.get("resize_ratio", 0.20))
    allow_duplicates = bool(cfg.get("mark_duplicates", False))
    slack_webhook = (cfg.get("notifications") or {}).get("slack_webhook", "")

    # NEW: DB initialization
    db_cfg = (cfg.get("database") or {})
    db_url = db_cfg.get("url", "")
    db_echo = bool(db_cfg.get("echo", False))
    db_create = bool(db_cfg.get("create_tables", True))
    init_db(db_url, echo=db_echo, create_tables=db_create)

    # NEW: unique session ID per run
    SESSION_ID = time.strftime("%Y%m%d-%H%M%S")

    enc_path = os.path.join(root, "data", "encodings.pkl")
    att_dir = os.path.join(root, "attendance")
    os.makedirs(att_dir, exist_ok=True)

    print(f"[INFO] Loading encodings from {enc_path}")
    if not os.path.exists(enc_path):
        print("[ERROR] Encodings file not found. Run build_encodings.py")
        return

    known_encs, known_names = load_encodings(enc_path)
    if not known_encs:
        print("[ERROR] No encodings loaded. Add images and rebuild.")
        return

    # --- Liveness parameters
    live_cfg = cfg.get("liveness", {}) or {}
    ear_thr = float(live_cfg.get("ear_threshold", 0.23))
    consec = int(live_cfg.get("consecutive_frames", 2))
    require_blink = bool(live_cfg.get("require_blink", True))

    # Track faces across frames
    next_track_id = 1
    tracks = {}  # track_id -> {'liveness': BlinkLiveness, 'last_box': (l,t,r,b), 'name': str}

    # Camera: reduce lag
    cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap = cv2.VideoCapture(cam_idx)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open camera {cam_idx}")
        return

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)

    print("[INFO] Press 'q' to quit.")
    t0 = time.time()
    fps = 0.0
    frame_idx = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            print("[WARN] Frame grab failed.")
            break

        do_process = (frame_idx % PROCESS_EVERY == 0)

        if do_process:
            small = cv2.resize(frame, (0, 0), fx=resize_ratio, fy=resize_ratio)
            rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

            boxes_small = face_recognition.face_locations(rgb_small, model=model)
            encs = face_recognition.face_encodings(rgb_small, boxes_small)
            lms = face_recognition.face_landmarks(rgb_small, boxes_small)

            # scale boxes to original coords & build simple tracks
            boxes_full = []
            for (top, right, bottom, left) in boxes_small:
                inv = 1.0 / resize_ratio
                T, R, B, L = int(top * inv), int(right * inv), int(bottom * inv), int(left * inv)
                boxes_full.append((L, T, R, B))

            # assign boxes to existing tracks by IoU
            assigned = set()
            track_assign = {}
            for ti, tdata in list(tracks.items()):
                best_iou, best_j = 0.0, -1
                for j, box in enumerate(boxes_full):
                    if j in assigned:
                        continue
                    iou_val = iou(tdata['last_box'], box)
                    if iou_val > best_iou:
                        best_iou, best_j = iou_val, j
                if best_j >= 0 and best_iou > 0.15:
                    track_assign[best_j] = ti
                    assigned.add(best_j)
                    tracks[ti]['last_box'] = boxes_full[best_j]

            # create new tracks for unassigned boxes
            for j, box in enumerate(boxes_full):
                if j in assigned:
                    continue
                tracks[next_track_id] = {
                    'liveness': BlinkLiveness(
                        ear_thresh=ear_thr,
                        consec_frames=consec,
                        require_blink=require_blink,
                        cooldown_sec=3.0
                    ),
                    'last_box': box,
                    'name': "Unknown",
                }
                track_assign[j] = next_track_id
                assigned.add(j)
                next_track_id += 1

            # render & logic
            for j, enc in enumerate(encs):
                # recognition
                dists = face_recognition.face_distance(known_encs, enc)
                idx = int(np.argmin(dists)) if len(dists) else -1
                name = "Unknown"
                best_dist = 1.0
                if idx != -1:
                    best_dist = float(dists[idx])
                    if best_dist < threshold:
                        name = known_names[idx]

                # liveness (per track)
                tid = track_assign.get(j)
                if tid is None:
                    continue
                tr = tracks[tid]
                tr['name'] = name

                lm = lms[j] if j < len(lms) else {}
                live_ok, _ear = tr['liveness'].update(lm)

                (L, T, R, B) = tr['last_box']
                color = (0, 255, 0) if (name != "Unknown" and live_ok) else (0, 0, 255)

                cv2.rectangle(frame, (L, T), (R, B), color, 2)

                label = f"{name}"
                if require_blink and not live_ok:
                    label += " [blink]"
                cv2.rectangle(frame, (L, B - 28), (R, B), color, -1)
                cv2.putText(frame, label, (L + 6, B - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

                # mark attendance once
                if name != "Unknown" and live_ok:
                    if is_db_enabled():
                        mark_attendance_db(
                            name=name,
                            distance=best_dist,
                            session_id=SESSION_ID,
                            allow_duplicates=allow_duplicates,
                            dedupe_scope="session"
                        )
                    else:
                        mark_attendance_csv(
                            att_dir, name, best_dist,
                            allow_duplicates=allow_duplicates,
                            session_id=SESSION_ID,
                            dedupe_scope="session"
                        )

                    cv2.circle(frame, (L + 10, T + 10), 5, (255, 255, 255), -1)
                    notify_slack(slack_webhook, f":white_check_mark: {name} marked present. dist={best_dist:.2f}")

        # FPS
        if do_process:
            now = time.time()
            dt = now - t0
            if dt > 0:
                fps = (1.0 / dt) / max(PROCESS_EVERY, 1)
            t0 = now
        cv2.putText(frame, f"FPS ~ {fps:.1f}", (10, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        cv2.imshow("Attendance – Webcam", frame)
        frame_idx += 1
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
