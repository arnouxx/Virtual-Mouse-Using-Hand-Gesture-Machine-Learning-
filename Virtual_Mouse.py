import cv2
import mediapipe as mp
import pyautogui 
import time

def main():
    cap = cv2.VideoCapture(0)
    hand_detector = mp.solutions.hands.Hands()
    drawing_utils = mp.solutions.drawing_utils
    screen_width, screen_height = pyautogui.size()
    index_y = 0

    last_left_click_time = 0
    last_right_click_time = 0
    last_scroll_time = 0
    click_cooldown = 1
    scroll_cooldown = 0.5

    while True:
        _, frame = cap.read()
        frame = cv2.flip(frame, 1)
        frame_height, frame_width, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        output = hand_detector.process(rgb_frame)
        hands = output.multi_hand_landmarks

        current_time = time.time()

        if hands:
            for hand in hands:
                drawing_utils.draw_landmarks(frame, hand)
                landmarks = hand.landmark

                index_finger_tip = landmarks[8]
                thumb_tip = landmarks[4]
                middle_finger_tip = landmarks[12]

                index_x = int(index_finger_tip.x * frame_width)
                index_y = int(index_finger_tip.y * frame_height)
                screen_index_x = screen_width / frame_width * index_x
                screen_index_y = screen_height / frame_height * index_y

                pyautogui.moveTo(screen_index_x, screen_index_y)
                cv2.circle(frame, (index_x, index_y), 10, (0, 255, 255), -1)

                thumb_x = int(thumb_tip.x * frame_width)
                thumb_y = int(thumb_tip.y * frame_height)
                cv2.circle(frame, (thumb_x, thumb_y), 10, (255, 0, 0), -1)

                distance_index_thumb = abs(index_y - thumb_y)
                if distance_index_thumb < 20:
                    if current_time - last_left_click_time > click_cooldown:
                        pyautogui.click()
                        last_left_click_time = current_time
                        cv2.circle(frame, (thumb_x, thumb_y), 10, (0, 255, 0), -1)

                middle_x = int(middle_finger_tip.x * frame_width)
                middle_y = int(middle_finger_tip.y * frame_height)
                distance_middle_thumb = abs(middle_y - thumb_y)
                if distance_middle_thumb < 20:
                    if current_time - last_right_click_time > click_cooldown:
                        pyautogui.rightClick()
                        last_right_click_time = current_time
                        cv2.circle(frame, (middle_x, middle_y), 10, (0, 0, 255), -1)

                distance_index_middle = abs(index_y - middle_y)
                if distance_index_middle < 40:
                    if current_time - last_scroll_time > scroll_cooldown:
                        if index_y < middle_y:
                            pyautogui.scroll(30)
                        else:
                            pyautogui.scroll(-30)
                        last_scroll_time = current_time
                        cv2.circle(frame, ((index_x + middle_x) // 2, (index_y + middle_y) // 2), 10, (255, 255, 0), -1)

        cv2.imshow('Virtual Mouse', frame)
        cv2.waitKey(1)

if __name__ == '__main__':
    main()
