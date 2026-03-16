from flask import Flask, render_template, request, redirect, url_for, session,flash
import mysql.connector
import cv2
import mediapipe as mp
import pyautogui
import time
from flask import Response

def generate_frames():
    cap = cv2.VideoCapture(0)
    hand_detector = mp.solutions.hands.Hands()
    drawing_utils = mp.solutions.drawing_utils
    screen_width, screen_height = pyautogui.size()
    index_y = 0

    last_left_click_time = 0
    last_right_click_time = 0
    last_scroll_time = 0
    scroll_cooldown = 0.5
    click_cooldown = 1

    dragging = False
    pinch_start_time = 0
    pinch_hold_threshold = 0.6     #takes some seconds to consider drag

    while True:
        success, frame = cap.read()
        if not success:
            break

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

                # Calculate pinch distance
                distance_index_thumb = abs(index_y - thumb_y)

                #drag vs click
                if distance_index_thumb < 20:
                    if not pinch_start_time:
                        pinch_start_time = current_time

                    elif (current_time - pinch_start_time > pinch_hold_threshold) and not dragging:
                        pyautogui.mouseDown()
                        dragging = True

                else:
                    # Fingers separated
                    if dragging:
                        pyautogui.mouseUp()
                        dragging = False
                    elif 0 < (current_time - pinch_start_time) < pinch_hold_threshold:
                        # Considered a click
                        if current_time - last_left_click_time > click_cooldown:
                            pyautogui.click()
                            last_left_click_time = current_time

                    pinch_start_time = 0  # reset timer

                # Visual indicator
                if dragging:
                    cv2.circle(frame, (index_x, index_y - 40), 15, (0, 0, 255), -1)
                    cv2.putText(frame, "Dragging", (index_x - 40, index_y - 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                # ---------------- RIGHT CLICK ----------------
                middle_y = int(middle_finger_tip.y * frame_height)
                distance_middle_thumb = abs(middle_y - thumb_y)

                if distance_middle_thumb < 20 and not dragging and current_time - last_right_click_time > click_cooldown:
                    pyautogui.rightClick()
                    last_right_click_time = current_time

                # ---------------- SCROLL ----------------
                distance_index_middle = abs(index_y - middle_y)
                if distance_index_middle < 40 and current_time - last_scroll_time > scroll_cooldown:
                    pyautogui.scroll(30 if index_y < middle_y else -30)
                    last_scroll_time = current_time

        _, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')



# ✅ Create the database connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="ai_virtual_mouse"
)

# ✅ Create the cursor from the db connection
cursor = db.cursor()

app = Flask(__name__)
app.secret_key = "your_secret_key"

# Home route
@app.route('/', methods=['GET', 'POST'])
def index():
    if 'user_id' in session:
        return render_template('index.html', email=session['email'])
    else:
     print("User not logged in")
     return redirect(url_for('login'))

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cursor.execute("SELECT * FROM users WHERE email = %s AND password = %s", (email, password))
        user = cursor.fetchone()

        if user:
            session['user_id'] = user[0] 
            session['username'] = user[1]
            session['email'] = user[2] 
            return redirect(url_for('index'))
        else:
            return "Invalid email or password"
            
    return render_template('login.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", (username, email, password))
        db.commit()
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/track')
def track():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('track.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/contact', methods=['POST'])
def contact():
    try:
        first_name = request.form.get('first_name')
        email = request.form.get('email')
        phone_number = request.form.get('phone_number')
        query_text = request.form.get('query')

        print("Received form:", first_name, email, phone_number, query_text)

        # ✅ Use the global cursor and db already connected at top
        cursor.execute("""
            INSERT INTO contact_queries (first_name, email, phone_number, query)
            VALUES (%s, %s, %s, %s)
        """, (first_name, email, phone_number, query_text))
        db.commit()

        flash("Query submitted successfully!", "success")
    except Exception as e:
        print("ERROR inserting into contact_queries:", e)
        flash("Something went wrong while submitting the form.", "danger")

    return redirect(url_for('form'))



@app.route('/delete_query/<int:query_id>', methods=['POST'])
def delete_query(query_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cursor.execute("DELETE FROM contact_queries WHERE id = %s", (query_id,))
    db.commit()
    return redirect(url_for('form'))

@app.route('/form')
def form():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        edit_id = request.args.get('edit_id', type=int)
    except:
        edit_id = None

    cursor.execute("SELECT * FROM contact_queries ORDER BY submitted_at DESC")
    data = cursor.fetchall()

    return render_template('form.html', form_data=data, edit_id=edit_id)

@app.route('/update_query/<int:query_id>', methods=['POST'])
def update_query(query_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    first_name = request.form['first_name']
    email = request.form['email']
    phone_number = request.form['phone_number']
    query = request.form['query']

    cursor.execute("""
        UPDATE contact_queries
        SET first_name = %s, email = %s, phone_number = %s, query = %s
        WHERE id = %s
    """, (first_name, email, phone_number, query, query_id))
    db.commit()

    return redirect(url_for('form'))

@app.route('/about')
def about():
    return render_template('about.html')








if __name__ == '__main__':
    app.run(debug=True)
