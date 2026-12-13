# ===== HandGesture Controller v5 =====
# Mode-lock system: ek ishara lock, badalna hai to poora haath kholo
# Banaya: Tayyab Faraz

import math
import os
import time
import urllib.request
from collections import Counter, deque

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import pyautogui

pyautogui.FAILSAFE = False
SCREEN_W, SCREEN_H = pyautogui.size()

FRAME_R = 80
SMOOTHING = 6
STABLE_FRAMES = 6

MODEL_FILE = "hand_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/"
             "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task")

THUMB_TIP = 4
INDEX_TIP, INDEX_PIP, INDEX_MCP = 8, 6, 5
MIDDLE_TIP, MIDDLE_PIP, MIDDLE_MCP = 12, 10, 9
RING_TIP, RING_PIP = 16, 14
PINKY_TIP, PINKY_PIP = 20, 18
WRIST = 0

HAND_LINES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
              (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),(15,16),
              (13,17),(17,18),(18,19),(19,20),(0,17)]

GUIDE = [
    "Point = Mouse",
    "Pinch = Click / Drag",
    "2x Pinch = Double click",
    "Peace = Right click",
    "Thumb+Pinky = Scroll",
    "Thumb UP = Volume +",
    "Thumb DOWN = Volume -",
    "Mutthi = Play/Pause",
    "KHULA HAATH = Reset",
    "Q = Band karo",
]


def download_model():
    if not os.path.exists(MODEL_FILE):
        print("Pehli baar model download ho raha hai...")
        try:
            urllib.request.urlretrieve(MODEL_URL, MODEL_FILE)
        except Exception:
            print("Model download nahi hua. Internet check karo.")
            raise SystemExit
        print("Model tayyar hai!")


def fingers_up(lm):
    result = []
    for tip, pip in [(INDEX_TIP, INDEX_PIP), (MIDDLE_TIP, MIDDLE_PIP),
                     (RING_TIP, RING_PIP), (PINKY_TIP, PINKY_PIP)]:
        result.append(1 if lm[tip].y < lm[pip].y else 0)
    return result


def thumb_state(lm):
    if lm[THUMB_TIP].y < lm[INDEX_MCP].y - 0.05:
        return "up"
    if lm[THUMB_TIP].y > lm[WRIST].y - 0.02:
        return "down"
    return "none"


def distance(a, b, w, h):
    return math.hypot((a.x - b.x) * w, (a.y - b.y) * h)


def pinch_ratio(lm, w, h):
    hand_size = distance(lm[WRIST], lm[MIDDLE_MCP], w, h)
    if hand_size == 0:
        return 1.0
    return distance(lm[THUMB_TIP], lm[INDEX_TIP], w, h) / hand_size


def read_gesture(lm, w, h, pinch_on):
    f = fingers_up(lm)
    thumb = thumb_state(lm)
    ratio = pinch_ratio(lm, w, h)
    pinch = ratio < 0.30 if not pinch_on else ratio < 0.45
    if f == [1, 1, 1, 1]:
        return "reset"
    if pinch and f[1] == 0 and f[2] == 0 and f[3] == 0:
        return "pinch"
    if f == [1, 0, 0, 0]:
        return "point"
    if f == [1, 1, 0, 0]:
        return "peace"
    if f == [0, 0, 0, 1] and thumb == "up":
        return "scroll"
    if f == [0, 0, 0, 0] and thumb == "up":
        return "vol_up"
    if f == [0, 0, 0, 0] and thumb == "down":
        return "vol_down"
    if f == [0, 0, 0, 0] and thumb == "none":
        return "fist"
    return "none"


def draw_hand(frame, lm, w, h):
    points = [(int(p.x * w), int(p.y * h)) for p in lm]
    for a, b in HAND_LINES:
        cv2.line(frame, points[a], points[b], (0, 255, 0), 2)
    for x, y in points:
        cv2.circle(frame, (x, y), 4, (0, 0, 255), cv2.FILLED)


def draw_guide(frame):
    overlay = frame.copy()
    cv2.rectangle(overlay, (5, 55), (225, 55 + len(GUIDE) * 20 + 8),
                  (0, 0, 0), cv2.FILLED)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
    for i, line in enumerate(GUIDE):
        cv2.putText(frame, line, (12, 75 + i * 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)


def move_mouse(lm, w, h, prev_x, prev_y):
    x = int(lm[INDEX_TIP].x * w)
    y = int(lm[INDEX_TIP].y * h)
    screen_x = int((x - FRAME_R) / (w - 2 * FRAME_R) * SCREEN_W)
    screen_y = int((y - FRAME_R) / (h - 2 * FRAME_R) * SCREEN_H)
    screen_x = max(0, min(SCREEN_W - 1, screen_x))
    screen_y = max(0, min(SCREEN_H - 1, screen_y))
    if abs(screen_x - prev_x) < 3 and abs(screen_y - prev_y) < 3:
        return prev_x, prev_y, x, y
    cur_x = prev_x + (screen_x - prev_x) / SMOOTHING
    cur_y = prev_y + (screen_y - prev_y) / SMOOTHING
    pyautogui.moveTo(cur_x, cur_y)
    return cur_x, cur_y, x, y


def main():
    download_model()
    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_FILE),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    landmarker = vision.HandLandmarker.create_from_options(options)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Camera nahi mila! Camera laga kar dobara chalao.")
        return
    cap.set(3, 640)
    cap.set(4, 480)
    prev_x, prev_y = SCREEN_W // 2, SCREEN_H // 2
    mode = None
    history = deque(maxlen=STABLE_FRAMES)
    last_action_time = 0
    pinch_start = 0
    last_pinch_time = 0
    dragging = False
    scroll_prev_y = None
    start = time.time()
    print("HandGesture Controller v5 chal raha hai. Q = band.")
    print("Yaad rakho: mode badalna hai to poora haath kholo.")
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp = int((time.time() - start) * 1000)
        result = landmarker.detect_for_video(mp_image, timestamp)
        now = time.time()
        label = "Haath camera ke saamne rakho"
        if result.hand_landmarks:
            lm = result.hand_landmarks[0]
            draw_hand(frame, lm, w, h)
            raw = read_gesture(lm, w, h, mode == "pinch")
            history.append(raw)
            stable = None
            if len(history) == STABLE_FRAMES:
                most, count = Counter(history).most_common(1)[0]
                if count >= STABLE_FRAMES - 1:
                    stable = most
            if stable == "reset":
                if dragging:
                    pyautogui.mouseUp()
                    dragging = False
                mode = None
                scroll_prev_y = None
                label = "RESET - naya ishara do"
            elif mode is None and stable not in (None, "none"):
                mode = stable
                if mode == "pinch":
                    pinch_start = now
                    if now - last_pinch_time < 0.5:
                        pyautogui.doubleClick()
                        last_pinch_time = 0
                        mode = None
                        history.clear()
                    else:
                        last_pinch_time = now
                elif mode == "peace":
                    pyautogui.rightClick()
                    mode = None
                    history.clear()
                elif mode == "fist":
                    pyautogui.press("playpause")
                    mode = None
                    history.clear()
            if mode == "point":
                label = "MOUSE - badalna hai to haath kholo"
                prev_x, prev_y, x, y = move_mouse(lm, w, h, prev_x, prev_y)
                cv2.circle(frame, (x, y), 14, (0, 255, 255), 3)
            elif mode == "pinch":
                if now - pinch_start > 0.3 and not dragging:
                    pyautogui.mouseDown()
                    dragging = True
                if dragging:
                    label = "DRAGGING - chhorna hai to haath kholo"
                    prev_x, prev_y, x, y = move_mouse(lm, w, h, prev_x, prev_y)
                    cv2.circle(frame, (x, y), 16, (255, 0, 255), 3)
                else:
                    label = "PINCH - click ke liye haath kholo"
                    if raw != "pinch" and stable == "point":
                        pyautogui.click()
                        mode = "point"
                        history.clear()
            elif mode == "scroll":
                label = "SCROLL - band karna hai to haath kholo"
                hand_y = lm[INDEX_PIP].y * h
                if scroll_prev_y is not None:
                    diff = scroll_prev_y - hand_y
                    if abs(diff) > 3:
                        pyautogui.scroll(int(diff * 2))
                scroll_prev_y = hand_y
            elif mode == "vol_up":
                label = "VOLUME + - rokna hai to haath kholo"
                if now - last_action_time > 0.12:
                    pyautogui.press("volumeup")
                    pyautogui.press("volumeup")
                    last_action_time = now
            elif mode == "vol_down":
                label = "VOLUME - - rokna hai to haath kholo"
                if now - last_action_time > 0.12:
                    pyautogui.press("volumedown")
                    pyautogui.press("volumedown")
                    last_action_time = now
            elif mode is None and stable == "none":
                label = "Ishara saaf karo, guide dekho"
        else:
            if dragging:
                pyautogui.mouseUp()
                dragging = False
            mode = None
            history.clear()
            scroll_prev_y = None
        cv2.rectangle(frame, (FRAME_R, FRAME_R),
                      (w - FRAME_R, h - FRAME_R), (255, 0, 255), 2)
        draw_guide(frame)
        cv2.putText(frame, label, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("HandGesture Controller v5 - Q = band", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    if dragging:
        pyautogui.mouseUp()
    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print("Band ho gaya. Shukriya!")


if __name__ == "__main__":
    main()
