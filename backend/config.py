"""Configuration for the Accident Detection System."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
UPLOAD_FOLDER = BASE_DIR / "uploads"
OUTPUT_FOLDER = BASE_DIR / "output"
ALLOWED_EXTENSIONS = {"mp4", "avi", "mov", "mkv", "webm"}

# Demo locations for hackathon (simulated)
DEMO_LOCATIONS = [
    {"lat": 12.9716, "lng": 77.5946, "address": "MG Road, Bangalore, Karnataka"},
    {"lat": 19.0760, "lng": 72.8777, "address": "Bandra-Worli Sea Link, Mumbai"},
    {"lat": 28.6139, "lng": 77.2090, "address": "Connaught Place, New Delhi"},
]

SECRET_KEY = os.environ.get("SECRET_KEY", "accident-detection-hackathon-2025")
