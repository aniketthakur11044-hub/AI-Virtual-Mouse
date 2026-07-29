import cv2
import mediapipe as mp
import math
import numpy as np
import streamlit as st
import pyautogui
import ctypes

# ==============================================================================
# ADVANCED WINDOWS DIRECTINPUT & VIRTUAL KEY DRIVER
# ==============================================================================
PUL = ctypes.POINTER(ctypes.c_ulong)

class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),
                ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),
                ("wParamL", ctypes.c_short),
                ("wParamH", ctypes.c_ushort)]

class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput),
                ("mi", MouseInput),
                ("hi", HardwareInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong),
                ("ii", Input_I)]

# Complete Key Data Table (VK Code, Hardware Scan Code, Extended Flag)
KEY_DATA = {
    'a':     {'vk': 0x41, 'scan': 0x1E, 'extended': False},
    'd':     {'vk': 0x44, 'scan': 0x20, 'extended': False},
    'left':  {'vk': 0x25, 'scan': 0x4B, 'extended': True},
    'right': {'vk': 0x27, 'scan': 0x4D, 'extended': True},
    'w':     {'vk': 0x57, 'scan': 0x11, 'extended': False},
    's':     {'vk': 0x53, 'scan': 0x1F, 'extended': False},
    'up':    {'vk': 0x26, 'scan': 0x48, 'extended': True},
    'down':  {'vk': 0x28, 'scan': 0x50, 'extended': True},
}

def press_key(key):
    """Press key sending both VK codes and Hardware DirectInput scan codes"""
    try:
        pyautogui.keyDown(key)
    except Exception:
        pass

    if key in KEY_DATA:
        info = KEY_DATA[key]
        extra = ctypes.c_ulong(0)
        ii_ = Input_I()

        # Send Virtual Key Press
        ii_.ki = KeyBdInput(info['vk'], info['scan'], 0, 0, ctypes.pointer(extra))
        x = Input(ctypes.c_ulong(1), ii_)
        try:
            ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
        except Exception:
            pass

        # Send DirectInput Scan Code Press
        flags = 0x0008  # KEYEVENTF_SCANCODE
        if info['extended']:
            flags |= 0x0001  # KEYEVENTF_EXTENDEDKEY
        ii_.ki = KeyBdInput(info['vk'], info['scan'], flags, 0, ctypes.pointer(extra))
        x = Input(ctypes.c_ulong(1), ii_)
        try:
            ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
        except Exception:
            pass

def release_key(key):
    """Release key sending both VK codes and Hardware DirectInput scan codes"""
    try:
        pyautogui.keyUp(key)
    except Exception:
        pass

    if key in KEY_DATA:
        info = KEY_DATA[key]
        extra = ctypes.c_ulong(0)
        ii_ = Input_I()

        # Send Virtual Key Release
        ii_.ki = KeyBdInput(info['vk'], info['scan'], 0x0002, 0, ctypes.pointer(extra)) # KEYEVENTF_KEYUP
        x = Input(ctypes.c_ulong(1), ii_)
        try:
            ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
        except Exception:
            pass

        # Send DirectInput Scan Code Release
        flags = 0x0008 | 0x0002  # KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP
        if info['extended']:
            flags |= 0x0001
        ii_.ki = KeyBdInput(info['vk'], info['scan'], flags, 0, ctypes.pointer(extra))
        x = Input(ctypes.c_ulong(1), ii_)
        try:
            ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
        except Exception:
            pass

# ==============================================================================
# MAIN VIRTUAL STEERING WHEEL FUNCTION
# ==============================================================================
def run_steering():
    st.title("🚗 AI Virtual Steering Wheel")
    st.write("Control your car games in real-time using hand gestures!")

    # Sidebar Options
    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ Settings")
    run = st.sidebar.checkbox("Start Camera", key="steering_cam")
    enable_keys = st.sidebar.checkbox("Enable Keyboard Input", value=True)
    key_mode = st.sidebar.selectbox("Control Keys", ["A / D Keys", "Left / Right Arrow Keys"])
    sensitivity = st.sidebar.slider("Steering Sensitivity (Degrees)", 5, 35, 12)

    st.sidebar.warning("⚠️ **IMPORTANT**: Click on your Game Window after starting the camera so key presses reach the game!")

    FRAME_WINDOW = st.image([])

    pyautogui.FAILSAFE = False
    pyautogui.PAUSE = 0

    if key_mode == "A / D Keys":
        left_key, right_key = 'a', 'd'
    else:
        left_key, right_key = 'left', 'right'

    if not run:
        st.info("👈 Check 'Start Camera' in the sidebar to start.")
        return

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        st.error("❌ Unable to open webcam. Make sure no other application is using the camera.")
        return

    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        max_num_hands=2,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7
    )
    draw = mp.solutions.drawing_utils

    current_state = "NEUTRAL"

    try:
        while run:
            success, frame = cap.read()
            if not success:
                st.warning("Cannot read webcam stream.")
                break

            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)

            angle = 0
            steering_detected = False

            if result.multi_hand_landmarks:
                num_hands = len(result.multi_hand_landmarks)

                # --- 2 HANDS MODE (Holding Real Steering Wheel) ---
                if num_hands == 2:
                    hand1 = result.multi_hand_landmarks[0]
                    hand2 = result.multi_hand_landmarks[1]

                    draw.draw_landmarks(frame, hand1, mp_hands.HAND_CONNECTIONS)
                    draw.draw_landmarks(frame, hand2, mp_hands.HAND_CONNECTIONS)

                    cx1, cy1 = int(hand1.landmark[9].x * w), int(hand1.landmark[9].y * h)
                    cx2, cy2 = int(hand2.landmark[9].x * w), int(hand2.landmark[9].y * h)

                    if cx1 > cx2:
                        cx1, cx2 = cx2, cx1
                        cy1, cy2 = cy2, cy1

                    cv2.line(frame, (cx1, cy1), (cx2, cy2), (0, 255, 0), 4)
                    cv2.circle(frame, (cx1, cy1), 12, (255, 0, 0), -1)
                    cv2.circle(frame, (cx2, cy2), 12, (0, 0, 255), -1)

                    dx = cx2 - cx1
                    dy = cy2 - cy1

                    angle = int(math.degrees(math.atan2(dy, dx)))
                    steering_detected = True

                # --- 1 HAND MODE (Wrist to Middle Finger Tilt Angle) ---
                elif num_hands == 1:
                    hand = result.multi_hand_landmarks[0]
                    draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

                    x0, y0 = int(hand.landmark[0].x * w), int(hand.landmark[0].y * h)
                    x9, y9 = int(hand.landmark[9].x * w), int(hand.landmark[9].y * h)

                    cv2.line(frame, (x0, y0), (x9, y9), (0, 255, 0), 4)
                    cv2.circle(frame, (x9, y9), 10, (0, 255, 255), -1)

                    dx = x9 - x0
                    dy = y9 - y0

                    angle = int(math.degrees(math.atan2(dx, -dy)))
                    steering_detected = True

            if steering_detected:
                center = (w // 2, h // 2)

                # Draw Steering Wheel Visual Overlay
                cv2.circle(frame, center, 100, (255, 255, 255), 3)

                spoke_rad = math.radians(angle)
                end_x1 = int(center[0] + 90 * math.cos(spoke_rad))
                end_y1 = int(center[1] + 90 * math.sin(spoke_rad))
                end_x2 = int(center[0] - 90 * math.cos(spoke_rad))
                end_y2 = int(center[1] - 90 * math.sin(spoke_rad))

                cv2.line(frame, (end_x2, end_y2), (end_x1, end_y1), (0, 0, 255), 5)

                # Determine Steering State
                if angle < -sensitivity:
                    new_state = "LEFT"
                    color = (0, 255, 0)
                elif angle > sensitivity:
                    new_state = "RIGHT"
                    color = (0, 0, 255)
                else:
                    new_state = "NEUTRAL"
                    color = (0, 255, 255)

                # Continuously Hold Keys when in State
                if enable_keys:
                    if new_state == "LEFT":
                        if current_state == "RIGHT":
                            release_key(right_key)
                        press_key(left_key)

                    elif new_state == "RIGHT":
                        if current_state == "LEFT":
                            release_key(left_key)
                        press_key(right_key)

                    elif new_state == "NEUTRAL":
                        release_key(left_key)
                        release_key(right_key)

                current_state = new_state

                # Visual HUD Text
                cv2.putText(frame, f"STEERING: {current_state}", (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.1, color, 3)
                cv2.putText(frame, f"Angle: {angle} deg", (20, 95),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            else:
                if enable_keys and current_state != "NEUTRAL":
                    release_key(left_key)
                    release_key(right_key)
                    current_state = "NEUTRAL"

                cv2.putText(frame, "Show hands to steer!", (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            FRAME_WINDOW.image(frame_rgb, channels="RGB")

    finally:
        if enable_keys:
            release_key(left_key)
            release_key(right_key)

        cap.release()
        hands.close()
        FRAME_WINDOW.empty()

if __name__ == "__main__":
    st.set_page_config(page_title="AI Virtual Steering Wheel", page_icon="🚗", layout="wide")
    run_steering()