# HandGesture Controller ✋

Control your computer with hand gestures using your webcam. No mouse needed — just your hand.

Built by **Tayyab Faraz**, an intermediate developer from Pakistan. I built and tested every version myself.

## Gestures

| Gesture | Action |
|---|---|
| ☝️ Point (index finger up) | Move mouse cursor |
| 🤏 Pinch (thumb + index, quick) | Left click |
| 🤏 Pinch and hold | Drag |
| 🤏 Pinch twice, fast | Double click |
| ✌️ Peace sign | Right click |
| 🤙 Thumb + pinky | Scroll mode (move hand up / down) |
| ✊ Fist | Play / Pause media |
| 🖐️ Open palm | Reset — unlock current mode |
| 👍 Thumb up (hold) | Volume up, fast |
| 👎 Thumb down (hold) | Volume down, fast |
| `Q` key | Quit |

**Mode-lock system:** once a gesture is recognized it locks in, so passing hand shapes cannot trigger the wrong action (scrolling will not change the volume, dragging will not click). To switch, open your whole hand — that resets the mode. A gesture must also stay stable for a few frames before it activates. An on-screen guide shows every gesture while the program runs, so a first-time user does not need to memorize anything.

## How to run

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/).
2. Install the libraries:

```bash
pip install -r requirements.txt
```

3. Run it:

```bash
python gesture_control.py
```

4. Allow camera access if asked. On the first run, a small hand-tracking model file downloads automatically. Keep your hand in front of the camera, in good light.

## How it works

- **MediaPipe HandLandmarker** (Tasks API) tracks 21 points on your hand from the webcam feed.
- The program checks which fingers are up, where the thumb is, and how close the thumb and index finger are, then matches that to a gesture.
- **PyAutoGUI** moves the mouse, clicks, scrolls, or presses media keys.
- Mouse movement is smoothed so the cursor does not shake, and pinch detection scales with hand size so it works near or far from the camera.

## Notes

- Works best in good light with your hand clearly visible.
- One hand at a time.
- This is my own implementation for learning — hand tracking itself comes from Google's MediaPipe library.

## License

MIT — free to use and learn from.
