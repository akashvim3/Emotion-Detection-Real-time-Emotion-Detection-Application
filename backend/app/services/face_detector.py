import cv2
import numpy as np
from mtcnn import MTCNN
import dlib
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class FaceDetector:
    def __init__(self, detector_type='mtcnn'):
        self.detector_type = detector_type

        if detector_type == 'mtcnn':
            self.detector = MTCNN(min_face_size=50, scale_factor=0.709)
        elif detector_type == 'dlib':
            self.detector = dlib.get_frontal_face_detector()
            self.predictor = dlib.shape_predictor('models/shape_predictor_68_face_landmarks.dat')
        elif detector_type == 'opencv':
            self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def detect_faces(self, frame: np.ndarray) -> List[dict]:
        """
        Detect faces in frame and return list of face data

        Returns:
            List of dicts with keys: bbox, landmarks, confidence
        """
        try:
            if self.detector_type == 'mtcnn':
                return self._detect_mtcnn(frame)
            elif self.detector_type == 'dlib':
                return self._detect_dlib(frame)
            elif self.detector_type == 'opencv':
                return self._detect_opencv(frame)
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return []

    def _detect_mtcnn(self, frame: np.ndarray) -> List[dict]:
        """MTCNN face detection with landmarks"""
        results = self.detector.detect_faces(frame)
        faces = []

        for result in results:
            if result['confidence'] > 0.7:  # Confidence threshold
                bbox = result['box']
                landmarks = result['keypoints']

                faces.append({
                    'bbox': [bbox[0], bbox[1], bbox[0] + bbox[2], bbox[1] + bbox[3]],
                    'landmarks': landmarks,
                    'confidence': result['confidence']
                })

        return faces

    def _detect_dlib(self, frame: np.ndarray) -> List[dict]:
        """Dlib face detection with 68-point landmarks"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.detector(gray)

        face_data = []
        for face in faces:
            # Get landmarks
            landmarks = self.predictor(gray, face)
            landmark_points = []
            for n in range(68):
                point = landmarks.part(n)
                landmark_points.append([point.x, point.y])

            face_data.append({
                'bbox': [face.left(), face.top(), face.right(), face.bottom()],
                'landmarks': landmark_points,
                'confidence': 0.9  # Dlib doesn't provide confidence
            })

        return face_data

    def _detect_opencv(self, frame: np.ndarray) -> List[dict]:
        """OpenCV Haar cascade detection"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(gray, 1.1, 4)

        face_data = []
        for (x, y, w, h) in faces:
            face_data.append({
                'bbox': [x, y, x + w, y + h],
                'landmarks': None,
                'confidence': 0.8  # OpenCV doesn't provide confidence
            })

        return face_data

    def align_face(self, frame: np.ndarray, face_data: dict, target_size: Tuple[int, int] = (224, 224)) -> Optional[
        np.ndarray]:
        """
        Align and crop face from frame

        Args:
            frame: Input image
            face_data: Face detection result
            target_size: Output face size

        Returns:
            Aligned face crop or None if alignment fails
        """
        try:
            bbox = face_data['bbox']
            landmarks = face_data.get('landmarks')

            # Extract face region with padding
            x1, y1, x2, y2 = bbox
            padding = int(0.2 * (x2 - x1))  # 20% padding

            x1 = max(0, x1 - padding)
            y1 = max(0, y1 - padding)
            x2 = min(frame.shape[1], x2 + padding)
            y2 = min(frame.shape[0], y2 + padding)

            face_crop = frame[y1:y2, x1:x2]

            # Resize to target size
            if face_crop.size > 0:
                face_aligned = cv2.resize(face_crop, target_size)
                return face_aligned

        except Exception as e:
            logger.error(f"Face alignment error: {e}")

        return None

    def track_faces(self, prev_faces: List[dict], curr_faces: List[dict], threshold: float = 0.5) -> List[dict]:
        """
        Track faces across frames using IoU matching

        Args:
            prev_faces: Previous frame face detections
            curr_faces: Current frame face detections
            threshold: IoU threshold for matching

        Returns:
            Current faces with tracking IDs
        """
        if not prev_faces:
            # Initialize tracking IDs
            for i, face in enumerate(curr_faces):
                face['track_id'] = i
            return curr_faces

        # Calculate IoU matrix
        iou_matrix = np.zeros((len(prev_faces), len(curr_faces)))

        for i, prev_face in enumerate(prev_faces):
            for j, curr_face in enumerate(curr_faces):
                iou_matrix[i][j] = self._calculate_iou(prev_face['bbox'], curr_face['bbox'])

        # Hungarian algorithm for optimal assignment (simplified greedy approach)
        matched_pairs = []
        used_prev = set()
        used_curr = set()

        # Find best matches above threshold
        while True:
            max_iou = 0
            best_pair = None

            for i in range(len(prev_faces)):
                for j in range(len(curr_faces)):
                    if i not in used_prev and j not in used_curr and iou_matrix[i][j] > max_iou and iou_matrix[i][
                        j] > threshold:
                        max_iou = iou_matrix[i][j]
                        best_pair = (i, j)

            if best_pair is None:
                break

            matched_pairs.append(best_pair)
            used_prev.add(best_pair[0])
            used_curr.add(best_pair[1])

        # Assign tracking IDs
        next_id = max([face.get('track_id', -1) for face in prev_faces] + [-1]) + 1

        for i, curr_face in enumerate(curr_faces):
            # Check if this face was matched
            matched = False
            for prev_idx, curr_idx in matched_pairs:
                if curr_idx == i:
                    curr_face['track_id'] = prev_faces[prev_idx]['track_id']
                    matched = True
                    break

            # Assign new ID if not matched
            if not matched:
                curr_face['track_id'] = next_id
                next_id += 1

        return curr_faces

    def _calculate_iou(self, bbox1: List[int], bbox2: List[int]) -> float:
        """Calculate Intersection over Union of two bounding boxes"""
        x1_1, y1_1, x2_1, y2_1 = bbox1
        x1_2, y1_2, x2_2, y2_2 = bbox2

        # Calculate intersection
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)

        if x2_i <= x1_i or y2_i <= y1_i:
            return 0.0

        intersection = (x2_i - x1_i) * (y2_i - y1_i)

        # Calculate union
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection

        return intersection / union if union > 0 else 0.0
