from flask import Flask, render_template, request, redirect, url_for, session
from gtts import gTTS
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import os
from datetime import datetime


# ==========================================
# APP CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = "ai_voice_generator_secret_key"


# ==========================================
# AUDIO FOLDER
# ==========================================

AUDIO_FOLDER = "static/audio"

os.makedirs(
    AUDIO_FOLDER,
    exist_ok=True
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = mysql.connector.connect(

        host="localhost",

        user="root",

        password="root",

        database="ai_voice_generator"

    )

    return connection


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ==========================================
# REGISTER
# ==========================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        username = request.form.get(
            "username"
        )

        email = request.form.get(
            "email"
        )

        password = request.form.get(
            "password"
        )

        confirm_password = request.form.get(
            "confirm_password"
        )


        # ------------------------------
        # EMPTY FIELD CHECK
        # ------------------------------

        if not username or not email or not password:

            return render_template(
                "register.html",
                error="Please fill all the fields."
            )


        # ------------------------------
        # PASSWORD MATCH CHECK
        # ------------------------------

        if password != confirm_password:

            return render_template(
                "register.html",
                error="Passwords do not match. Please try again."
            )


        # ------------------------------
        # DATABASE
        # ------------------------------

        connection = get_db_connection()

        cursor = connection.cursor()


        # ------------------------------
        # CHECK EXISTING EMAIL
        # ------------------------------

        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        existing_user = cursor.fetchone()


        if existing_user:

            cursor.close()

            connection.close()

            return render_template(
                "register.html",
                error="Email already registered. Please use another email or login."
            )


        # ------------------------------
        # PASSWORD HASH
        # ------------------------------

        hashed_password = generate_password_hash(
            password
        )


        # ------------------------------
        # INSERT USER
        # ------------------------------

        cursor.execute(
            """
            INSERT INTO users
            (username, email, password)
            VALUES (%s, %s, %s)
            """,
            (
                username,
                email,
                hashed_password
            )
        )


        connection.commit()


        cursor.close()

        connection.close()


        # ------------------------------
        # LOGIN PAGE
        # ------------------------------

        return redirect(
            url_for("login")
        )


    return render_template(
        "register.html"
    )


# ==========================================
# LOGIN
# ==========================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form.get(
            "email"
        )

        password = request.form.get(
            "password"
        )


        # ------------------------------
        # EMPTY FIELD
        # ------------------------------

        if not email or not password:

            return render_template(
                "login.html",
                error="Please enter your email and password."
            )


        # ------------------------------
        # DATABASE
        # ------------------------------

        connection = get_db_connection()

        cursor = connection.cursor(
            dictionary=True
        )


        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE email = %s
            """,
            (email,)
        )


        user = cursor.fetchone()


        cursor.close()

        connection.close()


        # ------------------------------
        # PASSWORD CHECK
        # ------------------------------

        if user and check_password_hash(
            user["password"],
            password
        ):

            session["user_id"] = user["id"]

            session["username"] = user["username"]

            return redirect(
                url_for("home")
            )


        # ------------------------------
        # INVALID LOGIN
        # ------------------------------

        return render_template(
            "login.html",
            error="Invalid email or password."
        )


    return render_template(
        "login.html"
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# ==========================================
# GENERATE VOICE
# ==========================================

@app.route(
    "/generate",
    methods=["POST"]
)
def generate_voice():


    # ------------------------------
    # LOGIN CHECK
    # ------------------------------

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    # ------------------------------
    # GET FORM DATA
    # ------------------------------

    text = request.form.get(
        "text"
    )

    language = request.form.get(
        "language",
        "en"
    )


    # ------------------------------
    # EMPTY TEXT
    # ------------------------------

    if not text or not text.strip():

        return render_template(
            "index.html",
            error="Please enter some text."
        )


    # ------------------------------
    # CHARACTER LIMIT
    # ------------------------------

    if len(text) > 1000:

        return render_template(
            "index.html",
            error="Text cannot exceed 1000 characters."
        )


    # ------------------------------
    # ALLOWED LANGUAGES
    # ------------------------------

    allowed_languages = [

        "en",
        "ta",
        "hi",
        "fr",
        "es"

    ]


    if language not in allowed_languages:

        language = "en"


    # ------------------------------
    # UNIQUE FILE NAME
    # ------------------------------

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )


    filename = (
        f"voice_{timestamp}.mp3"
    )


    file_path = os.path.join(
        AUDIO_FOLDER,
        filename
    )


    # ------------------------------
    # GENERATE AUDIO
    # ------------------------------

    speech = gTTS(
        text=text,
        lang=language
    )


    speech.save(
        file_path
    )


    # ------------------------------
    # SAVE HISTORY
    # ------------------------------

    connection = get_db_connection()

    cursor = connection.cursor()


    cursor.execute(
        """
        INSERT INTO voice_history
        (
            user_id,
            text_content,
            language,
            audio_file
        )
        VALUES
        (
            %s,
            %s,
            %s,
            %s
        )
        """,
        (
            session["user_id"],
            text,
            language,
            f"audio/{filename}"
        )
    )


    connection.commit()


    cursor.close()

    connection.close()


    # ------------------------------
    # SHOW RESULT
    # ------------------------------

    return render_template(
        "index.html",
        audio_file=f"audio/{filename}"
    )


# ==========================================
# VOICE HISTORY
# ==========================================

@app.route("/history")
def history():


    # ------------------------------
    # LOGIN CHECK
    # ------------------------------

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    connection = get_db_connection()

    cursor = connection.cursor(
        dictionary=True
    )


    cursor.execute(
        """
        SELECT *
        FROM voice_history
        WHERE user_id = %s
        ORDER BY created_at DESC
        """,
        (session["user_id"],)
    )


    history_data = cursor.fetchall()


    cursor.close()

    connection.close()


    return render_template(
        "history.html",
        voices=history_data
    )


# ==========================================
# DELETE VOICE
# ==========================================

@app.route(
    "/delete_voice/<int:voice_id>",
    methods=["POST"]
)
def delete_voice(voice_id):


    # ------------------------------
    # LOGIN CHECK
    # ------------------------------

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    connection = get_db_connection()

    cursor = connection.cursor(
        dictionary=True
    )


    # ------------------------------
    # GET VOICE
    # ------------------------------

    cursor.execute(
        """
        SELECT audio_file
        FROM voice_history
        WHERE id = %s
        AND user_id = %s
        """,
        (
            voice_id,
            session["user_id"]
        )
    )


    voice = cursor.fetchone()


    # ------------------------------
    # DELETE RECORD
    # ------------------------------

    if voice:

        cursor.execute(
            """
            DELETE FROM voice_history
            WHERE id = %s
            AND user_id = %s
            """,
            (
                voice_id,
                session["user_id"]
            )
        )


        connection.commit()


        # ------------------------------
        # DELETE AUDIO FILE
        # ------------------------------

        audio_file = voice["audio_file"]


        audio_path = os.path.join(
            "static",
            audio_file
        )


        if os.path.exists(audio_path):

            os.remove(audio_path)


    cursor.close()

    connection.close()


    return redirect(
        url_for("history")
    )


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
def dashboard():


    # ------------------------------
    # LOGIN CHECK
    # ------------------------------

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    connection = get_db_connection()

    cursor = connection.cursor()


    # ------------------------------
    # TOTAL VOICES
    # ------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM voice_history
        WHERE user_id = %s
        """,
        (session["user_id"],)
    )


    total_voices = cursor.fetchone()[0]


    # ------------------------------
    # ENGLISH
    # ------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM voice_history
        WHERE user_id = %s
        AND language = 'en'
        """,
        (session["user_id"],)
    )


    english_voices = cursor.fetchone()[0]


    # ------------------------------
    # TAMIL
    # ------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM voice_history
        WHERE user_id = %s
        AND language = 'ta'
        """,
        (session["user_id"],)
    )


    tamil_voices = cursor.fetchone()[0]


    # ------------------------------
    # OTHER LANGUAGES
    # ------------------------------

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM voice_history
        WHERE user_id = %s
        AND language NOT IN ('en', 'ta')
        """,
        (session["user_id"],)
    )


    other_voices = cursor.fetchone()[0]


    cursor.close()

    connection.close()


    return render_template(
        "dashboard.html",
        total_voices=total_voices,
        english_voices=english_voices,
        tamil_voices=tamil_voices,
        other_voices=other_voices
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True
    )