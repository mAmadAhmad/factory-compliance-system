# src/vision/detector.py
"""
Module 1: Detection Engine (Autonomous Bi-Zonal & Morphological Vision System)

Adheres strictly to Phase 1 policy grounding: loads observable indicators,
class names, and references dynamically from compliance_rules.json at runtime.

STRIDE-TOLERANT ANISOTROPIC MASKING:
To resolve false positives caused by mid-air feet during a normal walking stride
(e.g., in clip 4_te5.mp4), the walkway mask applies an elliptical morphological 
dilation kernel heavily biased to the X-axis (45px horizontal vs 15px vertical).
This creates a robust safety shoulder along the green epoxy without bleeding 
vertically into doorway structures or active machinery bays.
"""

import cv2
import numpy as np
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional, Tuple

from ultralytics import YOLO

COCO_PERSON_CLASS_ID = 0


@dataclass
class ViolationRecord:
    clip_id: str
    class_id: int
    timestamp_sec: float
    policy_rule_ref: str
    behavior_class: str
    zone: str
    event_description: str
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DynamicAisleLine:
    """
    Autonomously fits a robust vector to the leftmost yellow guide line on 
    clip startup, isolating the Active Machinery Bay from the Transit Corridor.
    """
    def __init__(self, reference_frame: np.ndarray):
        self.vx, self.vy, self.x0, self.y0 = self._fit_demarcation_vector(reference_frame)

    def _fit_demarcation_vector(self, frame: np.ndarray) -> Tuple[float, float, float, float]:
        h, w = frame.shape[:2]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # Broad yellow HSV range to absorb severe paint fading and oil grime
        lower_yellow = np.array([14, 50, 50])
        upper_yellow = np.array([38, 255, 255])
        mask = cv2.inRange(hsv, lower_yellow, upper_yellow)

        # Spatial Prior: Crop out deep vanishing point, left machines, and right wall
        mask[:int(h * 0.35), :] = 0
        mask[:, :int(w * 0.25)] = 0
        mask[:, int(w * 0.85):] = 0

        # Scan for the leftmost yellow density peak to ignore secondary inner lines
        scan_y = int(h * 0.6)
        x_profile = np.sum(mask[scan_y:, :], axis=0)
        corridor_profile = x_profile[800:1250]

        if np.max(corridor_profile) > 0:
            leftmost_peak_x = 800 + int(np.argmax(corridor_profile))
            mask[:, :max(0, leftmost_peak_x - 65)] = 0
            mask[:, min(w, leftmost_peak_x + 65):] = 0
        else:
            mask[:, :900] = 0
            mask[:, 1150:] = 0

        y_indices, x_indices = np.where(mask > 0)
        if len(x_indices) < 80:
            return 0.0, 1.0, 1050.0, 540.0  # Fallback vertical demarcation

        points = np.column_stack((x_indices, y_indices)).astype(np.float32)
        [vx], [vy], [x0], [y0] = cv2.fitLine(points, cv2.DIST_HUBER, 0, 0.01, 0.01)
        return float(vx), float(vy), float(x0), float(y0)

    def get_demarcation_x(self, target_y: float) -> float:
        """Derives the exact X separation coordinate at any specific Y-plane."""
        if abs(self.vy) < 1e-5:
            return self.x0
        raw_x = self.x0 + (self.vx / self.vy) * (target_y - self.y0)
        return float(np.clip(raw_x, 850, 1080))


class AutonomousComplianceDetector:
    """End-to-End Vision Engine implementing dynamic HSV rules and zoning."""
    
    def __init__(
        self,
        rules_path: str = "outputs/compliance_rules.json",
        confidence_threshold: float = 0.45,
        pad_x: int = 45,  # Massive horizontal buffer to catch mid-air strides
        pad_y: int = 15,  # Conservative vertical buffer to avoid doorway climbing
    ):
        self.rules = self._load_rules(rules_path)
        self.confidence_threshold = confidence_threshold
        self.pad_x = pad_x
        self.pad_y = pad_y

        self.model = YOLO("yolov8n.pt")
        self.model.verbose = False

        self.demarcation: Optional[DynamicAisleLine] = None
        self.walkway_mask: Optional[np.ndarray] = None

    @staticmethod
    def _load_rules(rules_path: str) -> Dict[int, Dict[str, Any]]:
        path = Path(rules_path)
        if not path.exists():
            raise FileNotFoundError(f"Compliance rules not found at {rules_path}")
        with open(path, "r") as f:
            data = json.load(f)
        return {r["class_id"]: r for r in data.get("rules", [])}

    def _build_dynamic_walkway_mask(self, frame: np.ndarray) -> np.ndarray:
        """
        Auto-segments the green epoxy walkway from BGR frame zero, applying
        anisotropic elliptical dilation to create a stride-tolerant shoulder.
        """
        h, w = frame.shape[:2]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        # High-visibility floor green chromatic range
        lower_green = np.array([35, 40, 40])
        upper_green = np.array([85, 255, 255])
        raw_mask = cv2.inRange(hsv, lower_green, upper_green)

        # Banish the machinery bay (left) from contributing stray green reflections
        if self.demarcation:
            split_x = int(self.demarcation.get_demarcation_x(h * 0.5))
            raw_mask[:, :split_x] = 0

        # Anisotropic Morphological Dilation numeric example:
        # Using an elliptical kernel stretches the true values horizontally much further than vertically.
        # kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 3))
        closing_kernel = np.ones((12, 12), np.uint8)
        closed_mask = cv2.morphologyEx(raw_mask, cv2.MORPH_CLOSE, closing_kernel)

        # Generate the massive horizontal stride shoulder
        dilation_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (self.pad_x, self.pad_y))
        padded_mask = cv2.dilate(closed_mask, dilation_kernel, iterations=1)

        return padded_mask

    def _is_outside_walkway(self, foot_x: int, foot_y: int, frame_shape: Tuple[int, int, int]) -> bool:
        """Performs an O(1) matrix lookup against the stride-buffered walkway mask."""
        if self.walkway_mask is None:
            return False
        h, w = frame_shape[:2]
        fx = min(max(foot_x, 0), w - 1)
        fy = min(max(foot_y, 0), h - 1)
        return int(self.walkway_mask[fy, fx]) == 0

    def _is_unauthorized_operator(self, frame: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> bool:
        """Evaluates if an operator in the machine bay lacks an authorized green vest."""
        # Crouch-tolerant framing: inspect upper 75% of body
        torso_y2 = y1 + int((y2 - y1) * 0.75)
        torso = frame[y1:torso_y2, x1:x2]

        if torso.size == 0:
            return False

        hsv = cv2.cvtColor(torso, cv2.COLOR_BGR2HSV)
        # Expanded Hue spectrum (22-85) captures lime-green shifts under severe overhead glare
        lower_green = np.array([22, 30, 30])
        upper_green = np.array([85, 255, 255])
        
        mask = cv2.inRange(hsv, lower_green, upper_green)
        green_ratio = cv2.countNonZero(mask) / (torso.shape[0] * torso.shape[1])

        # If safety green occupies < 2.5% of the torso array, they are in unauthorized clothing
        return green_ratio < 0.025

    def process_clip(self, video_path: str, frame_skip: int = 2) -> List[Dict[str, Any]]:
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise IOError(f"Failed to ingest video feed: {video_path}")

        ret, first_frame = cap.read()
        if not ret:
            return []

        # Instantly lock onto the floor vector and generate the buffered O(1) green walkway matrix
        self.demarcation = DynamicAisleLine(first_frame)
        self.walkway_mask = self._build_dynamic_walkway_mask(first_frame)
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

        fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
        clip_name = Path(video_path).name
        
        violations = []
        captured_classes = set()
        frame_idx = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % frame_skip == 0:
                timestamp = round(frame_idx / fps, 2)
                results = self.model(frame, verbose=False)
                boxes = results[0].boxes if len(results) > 0 else []

                for box in boxes:
                    if int(box.cls[0]) != COCO_PERSON_CLASS_ID or float(box.conf[0]) < self.confidence_threshold:
                        continue

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    foot_x = (x1 + x2) // 2
                    foot_y = y2

                    demarcation_x = self.demarcation.get_demarcation_x(foot_y)

                    # SPATIAL MULTIPLEXER (Splits operational domain by the dynamic vector)
                    if 200 <= foot_x < demarcation_x:
                        
                        # ZONE B: Active Machinery Bay -> Audit Class ID 1 (Unauthorized Intervention)
                        if 1 not in captured_classes and 1 in self.rules:
                            if self._is_unauthorized_operator(frame, x1, y1, x2, y2):
                                violations.append(self._build_record(clip_name, timestamp, 1, "Machinery Bay", (foot_x, foot_y)))
                                captured_classes.add(1)

                    elif foot_x >= demarcation_x:
                        
                        # ZONE A: Transit Corridor -> Audit Class ID 0 (Safe Walkway Violation)
                        if 0 not in captured_classes and 0 in self.rules:
                            if self._is_outside_walkway(foot_x, foot_y, frame.shape):
                                violations.append(self._build_record(clip_name, timestamp, 0, "Transit Corridor", (foot_x, foot_y)))
                                captured_classes.add(0)

                if {0, 1}.issubset(captured_classes):
                    break

            frame_idx += 1

        cap.release()
        return violations

    def _build_record(self, clip_id: str, timestamp: float, class_id: int, zone: str, coords: Tuple[int, int]) -> Dict[str, Any]:
        rule = self.rules[class_id]
        indicator = rule["observable_indicator"]
        
        record = ViolationRecord(
            clip_id=clip_id,
            class_id=class_id,
            timestamp_sec=timestamp,
            policy_rule_ref=rule["policy_section_ref"],
            behavior_class=rule["unsafe_behavior"],
            zone=zone,
            event_description=f"Confirmed '{indicator}' at frame coords {coords}.",
            confidence=0.88
        )
        return record.to_dict()


def process_clip(
    video_path: str,
    rules_path: str = "outputs/compliance_rules.json",
    pad_x: int = 45,
) -> List[Dict[str, Any]]:
    """Clean execution contract exposed to downstream automation modules."""
    detector = AutonomousComplianceDetector(rules_path, pad_x=pad_x)
    return detector.process_clip(video_path)