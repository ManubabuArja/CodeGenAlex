"""Flask backend for Real-Time Accident Detection System."""
import uuid
from datetime import datetime
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from config import (
    UPLOAD_FOLDER,
    OUTPUT_FOLDER,
    FRONTEND_DIR,
    ALLOWED_EXTENSIONS,
)
from detector import AccidentDetector

app = Flask(__name__)
CORS(app)

# Ensure folders exist
UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

# In-memory store for demo (replace with DB in production)
incidents = []
# Reuse one detector instance to avoid model reload on every upload.
detector = AccidentDetector()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def parse_client_location():
    """Parse location values sent from frontend geolocation API."""
    lat_raw = request.form.get("lat")
    lng_raw = request.form.get("lng")
    address = (request.form.get("address") or "").strip()

    if not lat_raw or not lng_raw:
        return None

    try:
        lat = round(float(lat_raw), 6)
        lng = round(float(lng_raw), 6)
    except (TypeError, ValueError):
        return None

    if not address:
        address = f"Lat {lat}, Lng {lng}"

    return {"lat": lat, "lng": lng, "address": address}


@app.route("/")
def serve_index():
    """Serve the web UI (open http://127.0.0.1:5000 in your browser)."""
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/styles.css")
def serve_styles():
    return send_from_directory(FRONTEND_DIR, "styles.css")


@app.route("/app.js")
def serve_app_js():
    return send_from_directory(FRONTEND_DIR, "app.js")


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Accident Detection API running"})


@app.route("/api/upload", methods=["POST"])
def upload_video():
    """Upload video and run accident detection."""
    if "video" not in request.files and "file" not in request.files:
        return jsonify({"error": "No video file provided"}), 400

    file = request.files.get("video") or request.files.get("file")
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify(
            {"error": f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}
        ), 400

    # Save uploaded file
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = UPLOAD_FOLDER / filename
    file.save(str(filepath))

    try:
        result = detector.analyze_video(str(filepath))

        if "error" in result:
            return jsonify(result), 500

        # Add location and notification info
        incident_id = str(uuid.uuid4())[:8].upper()
        location = parse_client_location()

        incident = {
            "incident_id": incident_id,
            "id": incident_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "accident_detected": result["accident_detected"],
            "confidence": result["confidence"],
            "threat_score": result.get("threat_score", result["confidence"]),
            "severity": result.get("severity", "none"),
            "original_file": filename,
            "processed_file": Path(result["processed_path"]).name if result.get("processed_path") else None,
            "location": location,
            "notifications_sent": [],
        }

        if result["accident_detected"] and location:
            incident["notifications_sent"] = [
                {
                    "recipient": "Police Station",
                    "status": "sent",
                    "message": f"Accident detected at {location['address']}. Severity: {result.get('severity', 'medium')}. Incident ID: {incident_id}",
                },
                {
                    "recipient": "Nearest Hospital",
                    "status": "sent",
                    "message": f"Road accident reported at {location['address']}. Please dispatch ambulance. Incident ID: {incident_id}",
                },
            ]

        incidents.append(incident)
        result["incident_id"] = incident_id
        result["location"] = location
        result["notifications"] = incident["notifications_sent"]
        result["threat_score"] = incident["threat_score"]

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e), "accident_detected": False}), 500


@app.route("/api/incidents", methods=["GET"])
def list_incidents():
    """List all incidents (for police/hospital dashboard)."""
    return jsonify({"incidents": incidents, "total": len(incidents)})


@app.route("/api/output/<filename>")
def serve_output(filename):
    """Serve processed video from output folder."""
    return send_from_directory(OUTPUT_FOLDER, filename, as_attachment=False)


@app.route("/api/uploads/<filename>")
def serve_upload(filename):
    """Serve original uploaded video."""
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=False)


if __name__ == "__main__":
    app.run(debug=True, port=5050)
