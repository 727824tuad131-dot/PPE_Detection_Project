
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

import sqlite3
import os
import uuid
import threading
import time
import cv2
import numpy as np

from datetime import datetime      


app = Flask(__name__)
CORS(app)

# Project folders
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
SNAPSHOT_FOLDER = os.path.join(BASE_DIR, "snapshots")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Database path
DB_PATH = os.path.join(BASE_DIR, "ppe_detection.db")

# Allowed video formats
ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv"}


# Database connection
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn 


# Check video format
def allowed_file(filename):
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Update video status
def update_status(video_id, status):
    conn = get_db_connection()

    try:
        conn.execute(
            "UPDATE videos SET status = ? WHERE id = ?",
            (status, video_id)
        )
        conn.commit()
    finally:
        conn.close()


# Background video processing
def process_video(video_id, file_path):
    try:
        update_status(video_id, "processing")

        print(f"Video {video_id} processing started")

        # Temporary simulation until YOLO integration
        time.sleep(5)

        update_status(video_id, "done")

        print(f"Video {video_id} processing completed")

    except Exception as e:
        try:
            update_status(video_id, "failed")
        except Exception as db_error:
            print("Status update error:", db_error)

        print("Processing error:", e)


# Save snapshot and violation details
def save_violation_snapshot(
    image,
    video_id,
    track_id,
    frame_number,
    missing_ppe,
    confidence,
    x1,
    y1,
    x2,
    y2
):
    if image is None:
        raise ValueError("Invalid image")

    height, width = image.shape[:2]

    # Validate crop coordinates
    x1 = max(0, min(int(x1), width))
    y1 = max(0, min(int(y1), height))
    x2 = max(0, min(int(x2), width))
    y2 = max(0, min(int(y2), height))

    if x2 <= x1 or y2 <= y1:
        raise ValueError("Invalid crop coordinates")

    # Crop worker image
    cropped_image = image[y1:y2, x1:x2]

    # Generate unique filename
    filename = f"violation_{uuid.uuid4().hex}.jpg"

    snapshot_path = os.path.join(
        SNAPSHOT_FOLDER,
        filename
    )

    # Save snapshot
    success = cv2.imwrite(snapshot_path, cropped_image)

    if not success:
        raise ValueError("Could not save snapshot")

    relative_path = f"snapshots/{filename}"

    conn = get_db_connection()

    try:
        # Check video exists
        video = conn.execute(
            "SELECT id FROM videos WHERE id = ?",
            (video_id,)
        ).fetchone()

        if video is None:
            raise ValueError("Video ID not found")

        # Insert violation
        cursor = conn.execute("""
            INSERT INTO violations (
                video_id,
                track_id,
                frame_number,
                missing_ppe,
                confidence,
                snapshot_path,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            video_id,
            track_id,
            frame_number,
            missing_ppe,
            confidence,
            relative_path,
            "open"
        ))

        violation_id = cursor.lastrowid
        conn.commit()

    except Exception:
        conn.rollback()

        if os.path.exists(snapshot_path):
            os.remove(snapshot_path)

        raise

    finally:
        conn.close()

    return {
        "violation_id": violation_id,
        "snapshot_path": relative_path,
        "snapshot_url": f"{request.host_url.rstrip('/')}/snapshots/{filename}"
    }


# Home API
@app.route("/", methods=["GET"])
def home():
    return "PPE Detection API is running"


# Upload video API
@app.route("/upload", methods=["POST"])
def upload_video():

    if "video" not in request.files:
        return jsonify({"error": "No video file provided"}), 400

    file = request.files["video"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid video format"}), 400

    original_name = secure_filename(file.filename)
    extension = original_name.rsplit(".", 1)[1].lower()

    saved_name = f"{uuid.uuid4().hex}.{extension}"

    file_path = os.path.join(UPLOAD_FOLDER, saved_name)

    file.save(file_path)

    conn = get_db_connection()

    try:
        cursor = conn.execute("""
            INSERT INTO videos (filename, status)
            VALUES (?, ?)
        """, (saved_name, "uploaded"))

        video_id = cursor.lastrowid
        conn.commit()

    finally:
        conn.close()

    # Start background processing
    thread = threading.Thread(
        target=process_video,
        args=(video_id, file_path),
        daemon=True
    )

    thread.start()

    return jsonify({
        "message": "Video uploaded successfully",
        "video_id": video_id,
        "filename": saved_name,
        "status": "uploaded"
    }), 201


# Get video processing status
@app.route("/videos/<int:video_id>/status", methods=["GET"])
def get_video_status(video_id):

    conn = get_db_connection()

    try:
        result = conn.execute(
            "SELECT status FROM videos WHERE id = ?",
            (video_id,)
        ).fetchone()
    finally:
        conn.close()

    if result is None:
        return jsonify({"error": "Video not found"}), 404

    return jsonify({
        "video_id": video_id,
        "status": result["status"]
    }), 200


# Create violation API
@app.route("/violations", methods=["POST"])
def create_violation():

    try:
        if "image" not in request.files:
            return jsonify({"error": "Image file is required"}), 400

        image_file = request.files["image"]

        if image_file.filename == "":
            return jsonify({"error": "No image selected"}), 400

        image_bytes = image_file.read()

        image_array = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({"error": "Invalid image file"}), 400

        video_id = int(request.form["video_id"])
        track_id = int(request.form["track_id"])
        frame_number = int(request.form["frame_number"])

        missing_ppe = request.form["missing_ppe"]
        confidence = float(request.form["confidence"])

        x1 = int(request.form["x1"])
        y1 = int(request.form["y1"])
        x2 = int(request.form["x2"])
        y2 = int(request.form["y2"])

        result = save_violation_snapshot(
            image,
            video_id,
            track_id,
            frame_number,
            missing_ppe,
            confidence,
            x1,
            y1,
            x2,
            y2
        )

        return jsonify({
            "message": "Violation saved successfully",
            "video_id": video_id,
            "track_id": track_id,
            "missing_ppe": missing_ppe,
            "confidence": confidence,
            **result
        }), 201

    except (ValueError, KeyError) as e:
        return jsonify({"error": str(e)}), 400

    except Exception as e:
        print("Violation error:", e)
        return jsonify({"error": "Internal server error"}), 500


# DAY 5: Get violations with optional filters
@app.route("/violations", methods=["GET"])
def get_violations():

    video_id = request.args.get("video_id")
    status = request.args.get("status")
    from_date = request.args.get("from")
    to_date = request.args.get("to")

    query = """
        SELECT
            id,
            video_id,
            track_id,
            frame_number,
            missing_ppe,
            confidence,
            snapshot_path,
            status,
            created_at
        FROM violations
        WHERE 1=1
    """

    params = []

    # Filter by video ID
    if video_id:
        try:
            video_id = int(video_id)
            if video_id <= 0:
                raise ValueError
        except ValueError:
            return jsonify({
                "error": "video_id must be a positive integer"
            }), 400

        query += " AND video_id = ?"
        params.append(video_id)

    # Filter by status
    if status:
        query += " AND LOWER(status) = LOWER(?)"
        params.append(status)

    # Validate date filters
    for date_value, field_name in [
        (from_date, "from"),
        (to_date, "to")
    ]:
        if date_value:
            try:
                datetime.strptime(date_value, "%Y-%m-%d")
            except ValueError:
                return jsonify({
                    "error": f"{field_name} must use YYYY-MM-DD format"
                }), 400

    # Filter from date
    if from_date:
        query += " AND date(created_at) >= date(?)"
        params.append(from_date)

    # Filter to date
    if to_date:
        query += " AND date(created_at) <= date(?)"
        params.append(to_date)

    query += " ORDER BY created_at DESC"

    conn = get_db_connection()

    try:
        rows = conn.execute(query, params).fetchall()

        violations = []

        for row in rows:
            item = dict(row)

            # Add image URL for frontend
            if item["snapshot_path"]:
                filename = os.path.basename(item["snapshot_path"])
                item["snapshot_url"] = (
                    f"{request.host_url.rstrip('/')}/snapshots/{filename}"
                )
            else:
                item["snapshot_url"] = None

            violations.append(item)

    finally:
        conn.close()

    return jsonify({
        "count": len(violations),
        "violations": violations
    }), 200


# Serve snapshot images
@app.route("/snapshots/<path:filename>", methods=["GET"])
def get_snapshot(filename):
    return send_from_directory(SNAPSHOT_FOLDER, filename)


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
