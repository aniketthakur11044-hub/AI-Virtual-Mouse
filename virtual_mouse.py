import streamlit as st
import cv2
import mediapipe as mp
import pyautogui
import time

def run_virtual_mouse():
    st.title("🖱 AI Virtual Mouse")
    st.write("Control your computer mouse using hand gestures.")

    run = st.sidebar.checkbox("Start Camera", key="mouse_cam")

    FRAME_WINDOW = st.image([])

    pyautogui.FAILSAFE = False

    screen_w, screen_h = pyautogui.size()

    if not run:
        return

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        st.error("Unable to open webcam.")
        return

    mp_hands = mp.solutions.hands

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.85,
        min_tracking_confidence=0.85
    )

    mp_draw = mp.solutions.drawing_utils

    tip_ids = [4, 8, 12, 16, 20]

    prev_x = 0
    prev_y = 0
    smoothening = 6

    last_left_click = 0
    left_click_delay = 0.5

    last_double_click = 0
    double_click_delay = 0.8

    last_scroll = 0
    scroll_delay = 0.12

    right_click_counter = 0
    right_click_threshold = 8

    dragging = False

    while run:
        success, frame = cap.read()

        if not success:
            st.warning("Cannot read webcam.")
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)
        h, w, _ = frame.shape

        if results.multi_hand_landmarks and results.multi_handedness:
            for handLms, handType in zip(
                results.multi_hand_landmarks,
                results.multi_handedness
            ):
                if handType.classification[0].label != "Right":
                    continue

                mp_draw.draw_landmarks(
                    frame,
                    handLms,
                    mp_hands.HAND_CONNECTIONS
                )

                lmList = []
                for id, lm in enumerate(handLms.landmark):
                    cx = int(lm.x * w)
                    cy = int(lm.y * h)
                    lmList.append((cx, cy))

                x = lmList[8][0]
                y = lmList[8][1]

                screen_x = screen_w / w * x
                screen_y = screen_h / h * y

                curr_x = prev_x + (screen_x - prev_x) / smoothening
                curr_y = prev_y + (screen_y - prev_y) / smoothening

                pyautogui.moveTo(curr_x, curr_y)

                prev_x = curr_x
                prev_y = curr_y

                fingers = []

                if (
                    lmList[4][1] < lmList[3][1] < lmList[2][1]
                    and abs(lmList[4][0] - lmList[8][0]) > 40
                ):
                    fingers.append(1)
                else:
                    fingers.append(0)

                for i in range(1, 5):
                    if lmList[tip_ids[i]][1] < lmList[tip_ids[i]-2][1]:
                        fingers.append(1)
                    else:
                        fingers.append(0)

                thumb_up = (
                    lmList[4][1] < lmList[3][1] < lmList[2][1]
                )

                other_closed = (
                    lmList[8][1] > lmList[6][1] and
                    lmList[12][1] > lmList[10][1] and
                    lmList[16][1] > lmList[14][1] and
                    lmList[20][1] > lmList[18][1]
                )

                # LEFT CLICK
                if fingers == [0, 1, 1, 0, 0]:
                    current = time.time()
                    if current - last_left_click > left_click_delay:
                        pyautogui.click()
                        last_left_click = current
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    right_click_counter = 0
                    cv2.putText(frame, "LEFT CLICK", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

                # DOUBLE CLICK
                elif thumb_up and other_closed:
                    current = time.time()
                    if current - last_double_click > double_click_delay:
                        pyautogui.doubleClick()
                        last_double_click = current
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    right_click_counter = 0
                    cv2.putText(frame, "DOUBLE CLICK", (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

                # RIGHT CLICK
                elif fingers == [0, 1, 0, 0, 0]:
                    right_click_counter += 1
                    if right_click_counter >= right_click_threshold:
                        pyautogui.rightClick()
                        right_click_counter = 0
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    cv2.putText(frame, "RIGHT CLICK", (20, 130), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)

                # DRAG & DROP
                elif fingers == [0, 0, 0, 0, 0]:
                    if not dragging:
                        pyautogui.mouseDown()
                        dragging = True
                    cv2.putText(frame, "DRAGGING", (20, 170), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2)

                # SCROLL
                elif fingers == [1, 1, 1, 1, 1]:
                    current = time.time()
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    if current - last_scroll > scroll_delay:
                        palm_y = lmList[9][1]
                        if palm_y < h // 2:
                            pyautogui.scroll(300)
                            cv2.putText(frame, "SCROLL UP", (20, 210), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                        else:
                            pyautogui.scroll(-300)
                            cv2.putText(frame, "SCROLL DOWN", (20, 210), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                        last_scroll = current
                    right_click_counter = 0

                else:
                    right_click_counter = 0
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False

                cv2.putText(frame, f"Fingers : {fingers}", (20, h - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        FRAME_WINDOW.image(frame_rgb, channels="RGB")

    cap.release()
    hands.close()
    FRAME_WINDOW.empty()

if __name__ == "__main__":
    st.set_page_config(
        page_title="AI Virtual Mouse",
        page_icon="🖱",
        layout="wide"
    )
    run_virtual_mouse()