"""import cv2
import mediapipe as mp
import random
import math
import numpy as np
from collections import deque

# --- 1. INITIALIZE FAST TRACKING ---
mp_hands = mp.solutions.hands

# TURBO BUTTON #1: Set model_complexity to 0 for a massive speed boost on CPUs
# We also slightly lower the confidence limits so it doesn't overthink
hands = mp_hands.Hands(
    max_num_hands=1, 
    model_complexity=0, 
    min_detection_confidence=0.5, 
    min_tracking_confidence=0.5
)
trail = deque(maxlen=15)

score = 0
fruits = []
cut_halves = []"""

import cv2
import cvzone
import mediapipe as mp
import random
import math
import numpy as np
from collections import deque

# --- 1. SETUP YOUR FRUIT IMAGES HERE ---
# Put your transparent .png files in the same folder as this script.
# Add or remove filenames from this list to change what spawns!
IMAGE_FILES = ['apple.png', 'orange.png', 'strawberry.png']

FRUIT_IMAGES = []
for path in IMAGE_FILES:
    # cv2.IMREAD_UNCHANGED is the magic word that keeps backgrounds transparent!
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is not None:
        img = cv2.resize(img, (80, 80)) # Force all images to be the same size
        FRUIT_IMAGES.append(img)
    else:
        print(f"Warning: Could not find '{path}'. Make sure it's in your project folder!")

if len(FRUIT_IMAGES) == 0:
    print("ERROR: No fruit images found! The game will crash. Please add images.")

# --- 2. INITIALIZE FAST TRACKING ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, model_complexity=0, min_detection_confidence=0.5, min_tracking_confidence=0.5)
trail = deque(maxlen=15)

score = 0
fruits = []
cut_halves = []



def spawn_fruit(w, h):
    return {
        'x': random.randint(100, w - 100),
        'y': h + 50, 
        'vx': random.uniform(-4, 4),   
        'vy': random.uniform(-25, -35), 
        'radius': 40,
        'color': (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
    }

# --- 2. START OPTIMIZED WEBCAM ---
cap = cv2.VideoCapture(0)

# TURBO BUTTON #2: Force the camera to a smaller 640x480 resolution
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("Starting Fast Game Engine... Start slicing!")

while cap.isOpened():
    success, frame = cap.read()
    if not success: continue

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    
    # 1. CREATE THE BLANK BACKGROUND
    game_canvas = np.zeros((h, w, 3), dtype=np.uint8)
    game_canvas[:] = (30, 30, 30) 

    # 2. TRACK THE HAND SILENTLY
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_frame)

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            index_finger = hand_landmarks.landmark[8]
            cx, cy = int(index_finger.x * w), int(index_finger.y * h)
            trail.appendleft((cx, cy))
    else:
       # THE FIX: Instead of trail.clear(), we make the blade retract smoothly
        if len(trail) > 0:
            trail.pop()
            
    # 3. GAME PHYSICS
    if random.randint(1, 100) <= 3:
        fruits.append(spawn_fruit(w, h))

    for fruit in fruits[:]: 
        fruit['x'] += fruit['vx']
        fruit['y'] += fruit['vy']
        fruit['vy'] += 1.5 

        cv2.circle(game_canvas, (int(fruit['x']), int(fruit['y'])), fruit['radius'], fruit['color'], -1)

        is_cut = False
        for point in trail:
            distance = math.sqrt((point[0] - fruit['x'])**2 + (point[1] - fruit['y'])**2)
            if distance < fruit['radius']:
                is_cut = True
                break

        if is_cut:
            score += 1
            fruits.remove(fruit)
            cut_halves.append({'x': fruit['x'], 'y': fruit['y'], 'vx': -8, 'vy': -5, 'radius': fruit['radius']//2, 'color': fruit['color']})
            cut_halves.append({'x': fruit['x'], 'y': fruit['y'], 'vx': 8, 'vy': -5, 'radius': fruit['radius']//2, 'color': fruit['color']})
            continue

        if fruit['y'] > h + 100:
            fruits.remove(fruit)

    for half in cut_halves[:]:
        half['x'] += half['vx']
        half['y'] += half['vy']
        half['vy'] += 1.5 
        cv2.circle(game_canvas, (int(half['x']), int(half['y'])), half['radius'], half['color'], -1)
        if half['y'] > h + 100:
            cut_halves.remove(half)

    for i in range(1, len(trail)):
        thickness = max(1, 15 - i) 
        cv2.line(game_canvas, trail[i - 1], trail[i], (0, 255, 255), thickness)

    cv2.putText(game_canvas, f"Score: {score}", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)

    # 4. SHOW THE BLANK CANVAS
    cv2.imshow("Smartboard Air Blade", game_canvas)

    # Check for exit
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    if cv2.getWindowProperty("Smartboard Air Blade", cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()