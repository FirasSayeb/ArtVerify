from flask import send_from_directory
import os
import io
import numpy as np
import psycopg2
import tensorflow as tf
from flask import Flask, request, jsonify
from PIL import Image, UnidentifiedImageError
import json
import uuid
app = Flask(__name__)

# Configuration
MODEL_PATH = os.path.join(
    "models",
    "artverify_mobilenet_v2",
    "best_model.keras"
)

IMAGE_SIZE = (224, 224)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE

# Load model once when the server starts
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = tf.keras.models.load_model(MODEL_PATH, compile=False)

print("ArtVerify model loaded successfully!")



def preprocess_image(image):

    image = image.convert("RGB")

    image = tf.image.resize_with_pad(
        np.array(image),
        224,
        224,
        antialias=True
    )

    image = tf.cast(image, tf.float32)

    image = np.expand_dims(image, axis=0)

    return image


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "ArtVerify API is running",
        "status": "success"
    })


@app.route('/login', methods=["POST"])
def login():
    conn = psycopg2.connect(
        database="Art",
        user="postgres",
        password="firas",
        host="localhost",
        port="5432"
    )

    email = request.form["email"]
    password = request.form["password"]

    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM users WHERE email = %s",
        (email,)
    )

    user = cur.fetchone()

    cur.close()
    conn.close()

    if user is None:
        return "Email not found", 404

    if user[3] == password:
        return "OK", 200
    else:
        return "Wrong Password", 401



@app.route('/signup', methods=["POST"])
def signup():
    conn = psycopg2.connect(
        database="Art",
        user="postgres",
        password="firas",
        host="localhost",
        port="5432"
    )

    try:
        email = request.form["email"].strip()
        password = request.form["password"]
        username = request.form["username"].strip()

        cur = conn.cursor()

        # Check if email already exists
        cur.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        user = cur.fetchone()

        if user is not None:
            return "User already exists", 400

        # Insert new user
        cur.execute(
            """
            INSERT INTO users(username, email, password)
            VALUES (%s, %s, %s)
            """,
            (username, email, password)
        )

        conn.commit()

        return "OK", 201

    except Exception as e:
        conn.rollback()
        print("Signup error:", e)
        return "Server error", 500

    finally:
        cur.close()
        conn.close()



@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"error": "No image provided."}), 400

    file = request.files["image"]
    email = request.form.get("email")

    if not email:
        return jsonify({"error": "Email is required."}), 400

    if not file.filename:
        return jsonify({"error": "No file selected."}), 400

    conn = None

    try:
        # Read image bytes once
        image_bytes = file.read()

        if not image_bytes:
            return jsonify({"error": "The uploaded file is empty."}), 400

        # Decode image
        image = Image.open(io.BytesIO(image_bytes))
        image.load()

        processed_image = preprocess_image(image)

        # Predict
        prediction = model.predict(processed_image, verbose=0)

        real_probability = float(prediction[0][0])
        fake_probability = 1.0 - real_probability

        if real_probability >= 0.5:
            result = "Real"
            confidence = real_probability
        else:
            result = "Fake"
            confidence = fake_probability

        # Prepare response
        result_data = {
            "status": "success",
            "prediction": result,
            "confidence": round(confidence * 100, 2),
            "probabilities": {
                "real": round(real_probability * 100, 2),
                "fake": round(fake_probability * 100, 2)
            }
        }

        # Save uploaded image
        upload_folder = os.path.join(app.root_path, "uploads")
        os.makedirs(upload_folder, exist_ok=True)

        extension = image.format.lower()
        if extension == "jpeg":
            extension = "jpg"

        filename = f"{uuid.uuid4().hex}.{extension}"
        image_path = os.path.join(upload_folder, filename)

        with open(image_path, "wb") as saved_file:
            saved_file.write(image_bytes)

        # Database connection
        conn = psycopg2.connect(
            database="Art",
            user="postgres",
            password="firas",
            host="localhost",
            port="5432"
        )

        cur = conn.cursor()

        # Find user
        cur.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        user = cur.fetchone()

        if user is None:
            cur.close()
            return jsonify({"error": "User not found."}), 404

        # Insert history
        cur.execute(
            """
            INSERT INTO history (image, message, userId)
            VALUES (%s, %s, %s)
            """,
            (
                "uploads/" + filename,
                json.dumps(result_data),
                user[0]
            )
        )

        conn.commit()
        cur.close()

        return jsonify(result_data), 200

    except (UnidentifiedImageError, OSError) as e:
        return jsonify({
            "error": "Invalid or corrupted image.",
            "details": str(e)
        }), 400

    except Exception as e:
        if conn:
            conn.rollback()

        return jsonify({
            "error": str(e)
        }), 500

    finally:
        if conn:
            conn.close()


@app.route('/history', methods=['GET'])
def history():

    email = request.args.get('email')

    if not email:
        return jsonify({"error": "Email is required"}), 400

    conn = None
    cur = None

    try:
        conn = psycopg2.connect(
            database="Art",
            user="postgres",
            password="firas",
            host="localhost",
            port="5432"
        )

        cur = conn.cursor()

        cur.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        user = cur.fetchone()

        if user is None:
            return jsonify({"error": "User not found"}), 404

        cur.execute(
            """
            SELECT id, image, message
            FROM history
            WHERE userId = %s
            ORDER BY id DESC
            """,
            (user[0],)
        )

        rows = cur.fetchall()

        results = []

        for row in rows:
            results.append({
                "id": row[0],
                "image": row[1],
                "message": row[2]
            })

        return jsonify(results), 200

    except Exception as e:
        print("History error:", str(e))
        return jsonify({"error": str(e)}), 500

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
    


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "Image exceeds the 10 MB limit."
    }), 413

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(
        os.path.join(app.root_path, 'uploads'),
        filename
    )


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
