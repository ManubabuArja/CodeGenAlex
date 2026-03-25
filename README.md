# Real-Time Accident Detection System

AI-powered road accident detection using CCTV surveillance, YOLO object detection, and motion analysis. Designed for smart city emergency response with instant alerts to police and hospitals.

## Features

- **Video Upload & Analysis**: Upload CCTV footage (prototype mode) for accident detection
- **YOLO + Motion Analysis**: Detects vehicles, tracks motion patterns, identifies collision events
- **Accident/No Accident Output**: Clear result with confidence score and severity
- **Simulated Location**: Demo location data for hackathon presentation
- **Notification Simulation**: Alerts to Police and Hospital (you act as both in demo)
- **Police & Hospital Dashboards**: Separate views to simulate control centers

## Project Structure

```
Real Time Accident Detection/
├── backend/
│   ├── app.py          # Flask API
│   ├── config.py       # Configuration
│   └── detector.py     # YOLO + motion-based accident detection
├── frontend/
│   ├── index.html      # Main UI
│   ├── styles.css      # Styling
│   └── app.js          # Frontend logic
├── uploads/            # Uploaded videos (auto-created)
├── output/             # Processed videos (auto-created)
├── requirements.txt
└── README.md
```

## Setup

### 1. Install Dependencies

```bash
cd "c:\Users\LENOVO\OneDrive\Desktop\Real Time Accident Detection"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the Backend

```bash
cd backend
python app.py
```

The API runs at `http://127.0.0.1:5000`.

### 3. Open the app in your browser

**Use this URL (HTTP, not HTTPS):**

**http://127.0.0.1:5000**

The Flask server now serves the UI and the API together. Opening `127.0.0.1:5000` without a page before caused “invalid response” — that is fixed.

Optional: you can still open `frontend/index.html` as a file; it will call the API at `http://127.0.0.1:5000` when the backend is running.

## Usage (Hackathon Demo)

1. **Upload Video**: Drag & drop or click to upload a traffic/accident video
2. **Wait for Analysis**: AI processes the video (YOLO + motion heuristics)
3. **View Result**: See "ACCIDENT DETECTED" or "NO ACCIDENT" with confidence
4. **Police View**: Simulates police control center with incident location & severity
5. **Hospital View**: Simulates emergency response center for ambulance dispatch

## Tech Stack

- **Backend**: Python, Flask, Ultralytics YOLOv8, OpenCV
- **Frontend**: HTML5, CSS3, Vanilla JS
- **Detection**: YOLOv8 (vehicle detection) + frame-diff motion analysis

## Notes

- First run downloads YOLOv8n (~6MB) automatically
- Demo locations are randomized from Indian cities (Bangalore, Mumbai, Delhi)
- For production: integrate real geolocation (GPS/CCTV metadata) and SMS/API notifications
