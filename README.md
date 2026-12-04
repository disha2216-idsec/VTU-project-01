# Fall Detection Mini Project

A simple educational fall-detection prototype using Python, OpenCV, and MediaPipe Pose.

## Features
- Reads live video from the webcam.
- Detects shoulder and hip landmarks.
- Calculates torso angle.
- Looks for a rapid change from upright to nearly horizontal posture.
- Requires the condition to persist for several consecutive frames.
- Displays `NORMAL` or `POSSIBLE_FALL`.

## Requirements
- Python 3.10 or 3.11 recommended
- A working webcam

## Setup (Windows)
Open Command Prompt in this folder and run:

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Press **Q** in the camera window to stop the program.

## Testing
Try standing normally, sitting, bending, and then a safe, controlled movement from standing to lying down. Keep the full upper body visible in the camera. Thresholds may need adjustment for camera angle, distance, and lighting.

## Important limitation
This is a student prototype for demonstration only. It can produce false positives or miss falls. It must not be used as a medical device or as the only emergency alert system.
