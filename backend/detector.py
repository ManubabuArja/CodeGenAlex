"""Accident detection engine using temporal multi-frame scoring."""
import cv2
import numpy as np
from collections import deque
from pathlib import Path
from ultralytics import YOLO

VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}


class AccidentDetector:
    """Detect accidents using per-frame risk and temporal persistence."""

    def __init__(self, model_path: str = "yolov8n.pt"):
        self.model = YOLO(model_path)

    def _get_motion_intensity(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        return float(np.mean(cv2.absdiff(gray1, gray2)))

    def _max_iou(self, boxes: list) -> float:
        if len(boxes) < 2:
            return 0.0
        best = 0.0
        for i in range(len(boxes)):
            x1, y1, x2, y2 = boxes[i]
            area1 = max(0, x2 - x1) * max(0, y2 - y1)
            for j in range(i + 1, len(boxes)):
                a1, b1, a2, b2 = boxes[j]
                area2 = max(0, a2 - a1) * max(0, b2 - b1)
                ix1, iy1 = max(x1, a1), max(y1, b1)
                ix2, iy2 = min(x2, a2), min(y2, b2)
                inter_area = max(0, ix2 - ix1) * max(0, iy2 - iy1)
                union = max(area1 + area2 - inter_area, 1)
                best = max(best, inter_area / union)
        return best

    def analyze_video(self, video_path: str) -> dict:
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return {"error": "Could not open video file", "accident_detected": False}

        fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        output_dir = Path(video_path).parent.parent / "output"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"processed_{Path(video_path).name}"
        out = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), max(1, fps // 2), (width, height))

        target_sample_fps = 4
        sample_interval = max(1, int(fps / target_sample_fps))

        frame_idx = 0
        analyzed_frame_count = 0
        vehicle_count = 0
        prev_frame = None
        motion_scores = []
        risk_scores = []
        accident_frames_list = []
        temporal_window = deque(maxlen=8)

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_interval != 0:
                frame_idx += 1
                continue

            analyzed_frame_count += 1
            infer_frame = frame
            if width > 960:
                scale = 960.0 / float(width)
                infer_frame = cv2.resize(frame, (960, int(height * scale)))

            results = self.model(infer_frame, verbose=False, imgsz=640, conf=0.35, iou=0.5)[0]

            vehicle_boxes = []
            vehicle_count = 0
            for box in results.boxes:
                cls_id = int(box.cls[0])
                if cls_id in VEHICLE_CLASSES:
                    vehicle_count += 1
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    if infer_frame is not frame:
                        sx = width / infer_frame.shape[1]
                        sy = height / infer_frame.shape[0]
                        x1, x2 = int(x1 * sx), int(x2 * sx)
                        y1, y2 = int(y1 * sy), int(y2 * sy)
                    vehicle_boxes.append((x1, y1, x2, y2))

            motion = 0.0
            if prev_frame is not None:
                motion = self._get_motion_intensity(prev_frame, frame)
                motion_scores.append(motion)

            max_iou = self._max_iou(vehicle_boxes)
            motion_norm = min(motion / 28.0, 1.0)
            proximity_score = min(max_iou / 0.09, 1.0)
            density_score = min(vehicle_count / 7.0, 1.0)

            frame_risk = 0.50 * motion_norm + 0.35 * proximity_score + 0.15 * density_score
            temporal_window.append(frame_risk)
            smooth_risk = float(np.mean(temporal_window))
            risk_scores.append(smooth_risk)

            # Multi-frame persistence rule: several consecutive high-risk windows.
            if smooth_risk >= 0.62 and sum(1 for r in temporal_window if r >= 0.58) >= 4:
                accident_frames_list.append(frame_idx)
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, 0), (width, height), (0, 0, 255), -1)
                cv2.addWeighted(overlay, 0.18, frame, 0.82, 0, frame)
                cv2.putText(
                    frame,
                    "POTENTIAL ACCIDENT",
                    (max(20, width // 8), max(60, height // 5)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1.2,
                    (0, 0, 255),
                    3,
                )

            prev_frame = frame.copy()
            out.write(frame)
            frame_idx += 1

            # Early exit only when confidence is already strong and persistent.
            if len(accident_frames_list) >= 6 and analyzed_frame_count >= 32:
                break

        cap.release()
        out.release()

        analyzed = max(1, analyzed_frame_count)
        accident_ratio = len(accident_frames_list) / analyzed
        peak_risk = max(risk_scores) if risk_scores else 0.0
        mean_risk = float(np.mean(risk_scores)) if risk_scores else 0.0
        motion_peak = max(motion_scores) if motion_scores else 0.0
        motion_var = float(np.std(motion_scores)) if motion_scores else 0.0

        normalized_score = min((0.45 * peak_risk) + (0.35 * mean_risk) + (0.20 * min(accident_ratio * 3.0, 1.0)), 1.0)
        accident_detected = (
            (len(accident_frames_list) >= 3 and accident_ratio >= 0.06 and normalized_score >= 0.56)
            or (motion_peak >= 36.0 and motion_var >= 8.0 and accident_ratio >= 0.04)
        )

        if not accident_detected:
            normalized_score *= 0.48

        if accident_detected:
            severity = "high" if normalized_score >= 0.78 else "medium" if normalized_score >= 0.60 else "low"
        else:
            severity = "none"

        severity_weight = {"none": 0.0, "low": 0.08, "medium": 0.18, "high": 0.3}[severity]
        threat_score = min(
            (normalized_score * 0.60)
            + (min(accident_ratio * 2.0, 1.0) * 0.20)
            + (min(motion_var / 24.0, 1.0) * 0.20)
            + severity_weight,
            0.97,
        )

        return {
            "accident_detected": accident_detected,
            "confidence": round(normalized_score * 100, 1),
            "threat_score": round(threat_score * 100, 1),
            "severity": severity,
            "frames_with_detection": accident_frames_list[:15],
            "processed_path": str(output_path),
            "vehicle_count": vehicle_count,
            "total_frames_analyzed": analyzed_frame_count,
        }
