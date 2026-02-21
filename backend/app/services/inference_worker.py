import threading
import queue
import time
import logging
import numpy as np
from typing import Dict, List, Optional, Callable
from app.services.face_detector import FaceDetector
from app.services.emotion_detector import EmotionDetector
import cv2
import base64
import json

logger = logging.getLogger(__name__)


class InferenceWorker:
    """Scalable inference worker for processing video frames"""

    def __init__(self, worker_id: int, result_callback: Callable,
                 face_detector_type='mtcnn', emotion_model_path=None,
                 max_queue_size=100):

        self.worker_id = worker_id
        self.result_callback = result_callback
        self.max_queue_size = max_queue_size

        # Initialize detectors
        self.face_detector = FaceDetector(face_detector_type)
        self.emotion_detector = EmotionDetector(emotion_model_path)

        # Processing queue
        self.input_queue = queue.Queue(maxsize=max_queue_size)
        self.is_running = False
        self.worker_thread = None

        # Statistics
        self.stats = {
            'frames_processed': 0,
            'faces_detected': 0,
            'processing_time_total': 0.0,
            'errors': 0
        }

        # Face tracking state
        self.previous_faces = {}  # session_id -> List[face_data]

    def start(self):
        """Start the worker thread"""
        if not self.is_running:
            self.is_running = True
            self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.worker_thread.start()
            logger.info(f"Inference worker {self.worker_id} started")

    def stop(self):
        """Stop the worker thread"""
        self.is_running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5)
        logger.info(f"Inference worker {self.worker_id} stopped")

    def submit_frame(self, frame_data: Dict) -> bool:
        """
        Submit frame for processing

        Args:
            frame_data: {
                'session_id': str,
                'participant_id': str,
                'frame': base64 encoded image or numpy array,
                'timestamp': float,
                'frame_id': str
            }

        Returns:
            True if successfully queued, False if queue is full
        """
        try:
            self.input_queue.put_nowait(frame_data)
            return True
        except queue.Full:
            logger.warning(f"Worker {self.worker_id} queue is full, dropping frame")
            return False

    def _worker_loop(self):
        """Main worker loop"""
        logger.info(f"Worker {self.worker_id} processing loop started")

        while self.is_running:
            try:
                # Get frame data with timeout
                try:
                    frame_data = self.input_queue.get(timeout=1.0)
                except queue.Empty:
                    continue

                # Process frame
                start_time = time.time()
                self._process_frame(frame_data)
                processing_time = time.time() - start_time

                # Update statistics
                self.stats['frames_processed'] += 1
                self.stats['processing_time_total'] += processing_time

                # Mark task as done
                self.input_queue.task_done()

            except Exception as e:
                logger.error(f"Worker {self.worker_id} error: {e}")
                self.stats['errors'] += 1

    def _process_frame(self, frame_data: Dict):
        """Process a single frame"""
        try:
            session_id = frame_data['session_id']
            participant_id = frame_data['participant_id']
            timestamp = frame_data['timestamp']
            frame_id = frame_data.get('frame_id', str(time.time()))

            # Decode frame
            frame = self._decode_frame(frame_data['frame'])
            if frame is None:
                return

            # Detect faces
            faces = self.face_detector.detect_faces(frame)

            if not faces:
                # No faces detected
                result = {
                    'session_id': session_id,
                    'participant_id': participant_id,
                    'timestamp': timestamp,
                    'frame_id': frame_id,
                    'faces': [],
                    'processing_time': 0,
                    'worker_id': self.worker_id
                }
                self.result_callback(result)
                return

            # Track faces across frames
            prev_faces = self.previous_faces.get(session_id, [])
            tracked_faces = self.face_detector.track_faces(prev_faces, faces)
            self.previous_faces[session_id] = tracked_faces

            # Process each face
            face_results = []
            face_crops = []
            face_ids = []

            for face_data in tracked_faces:
                # Align face
                face_crop = self.face_detector.align_face(frame, face_data)

                if face_crop is not None:
                    face_crops.append(face_crop)
                    face_ids.append(str(face_data.get('track_id', 0)))

            # Batch emotion detection
            if face_crops:
                emotion_predictions = self.emotion_detector.predict_batch(face_crops, face_ids)

                for i, (face_data, predictions) in enumerate(zip(tracked_faces, emotion_predictions)):
                    if i < len(emotion_predictions):
                        # Get dominant emotion
                        dominant_emotion, confidence = self.emotion_detector.get_dominant_emotion(predictions)

                        # Calculate valence/arousal
                        valence, arousal = self.emotion_detector.calculate_valence_arousal(predictions)

                        face_result = {
                            'face_id': str(face_data.get('track_id', i)),
                            'bbox': face_data['bbox'],
                            'confidence': face_data['confidence'],
                            'emotions': predictions,
                            'dominant_emotion': dominant_emotion,
                            'dominant_confidence': confidence,
                            'valence': valence,
                            'arousal': arousal,
                            'landmarks': face_data.get('landmarks')
                        }

                        face_results.append(face_result)

            # Update statistics
            self.stats['faces_detected'] += len(face_results)

            # Send result
            result = {
                'session_id': session_id,
                'participant_id': participant_id,
                'timestamp': timestamp,
                'frame_id': frame_id,
                'faces': face_results,
                'processing_time': time.time() - timestamp if 'timestamp' in frame_data else 0,
                'worker_id': self.worker_id
            }

            self.result_callback(result)

        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            self.stats['errors'] += 1

    def _decode_frame(self, frame_data) -> Optional[np.ndarray]:
        """Decode frame from various input formats"""
        try:
            if isinstance(frame_data, str):
                # Base64 encoded image
                img_bytes = base64.b64decode(frame_data)
                img_array = np.frombuffer(img_bytes, dtype=np.uint8)
                frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                return frame

            elif isinstance(frame_data, np.ndarray):
                # Already decoded numpy array
                return frame_data

            elif isinstance(frame_data, dict) and 'data' in frame_data:
                # Structured frame data
                return self._decode_frame(frame_data['data'])

        except Exception as e:
            logger.error(f"Frame decoding error: {e}")

        return None

    def get_statistics(self) -> Dict:
        """Get worker statistics"""
        stats = self.stats.copy()

        if stats['frames_processed'] > 0:
            stats['avg_processing_time'] = stats['processing_time_total'] / stats['frames_processed']
            stats['avg_faces_per_frame'] = stats['faces_detected'] / stats['frames_processed']
        else:
            stats['avg_processing_time'] = 0.0
            stats['avg_faces_per_frame'] = 0.0

        stats['queue_size'] = self.input_queue.qsize()
        stats['is_running'] = self.is_running

        return stats


class InferenceManager:
    """Manages multiple inference workers for horizontal scaling"""

    def __init__(self, num_workers=2, result_callback=None):
        self.num_workers = num_workers
        self.result_callback = result_callback or self._default_result_callback
        self.workers = []
        self.current_worker = 0  # Round-robin assignment
        self.lock = threading.Lock()

    def start(self):
        """Start all workers"""
        for i in range(self.num_workers):
            worker = InferenceWorker(i, self.result_callback)
            worker.start()
            self.workers.append(worker)

        logger.info(f"Started {self.num_workers} inference workers")

    def stop(self):
        """Stop all workers"""
        for worker in self.workers:
            worker.stop()
        self.workers.clear()
        logger.info("Stopped all inference workers")

    def submit_frame(self, frame_data: Dict) -> bool:
        """Submit frame to next available worker"""
        if not self.workers:
            return False

        # Round-robin worker selection
        with self.lock:
            worker = self.workers[self.current_worker]
            self.current_worker = (self.current_worker + 1) % len(self.workers)

        return worker.submit_frame(frame_data)

    def get_statistics(self) -> Dict:
        """Get combined statistics from all workers"""
        total_stats = {
            'workers': [],
            'total_frames_processed': 0,
            'total_faces_detected': 0,
            'total_errors': 0,
            'total_processing_time': 0.0
        }

        for worker in self.workers:
            worker_stats = worker.get_statistics()
            total_stats['workers'].append(worker_stats)
            total_stats['total_frames_processed'] += worker_stats['frames_processed']
            total_stats['total_faces_detected'] += worker_stats['faces_detected']
            total_stats['total_errors'] += worker_stats['errors']
            total_stats['total_processing_time'] += worker_stats['processing_time_total']

        if total_stats['total_frames_processed'] > 0:
            total_stats['avg_processing_time'] = (
                    total_stats['total_processing_time'] / total_stats['total_frames_processed']
            )
            total_stats['avg_faces_per_frame'] = (
                    total_stats['total_faces_detected'] / total_stats['total_frames_processed']
            )

        return total_stats

    def _default_result_callback(self, result: Dict):
        """Default callback that just logs results"""
        logger.info(f"Inference result: {len(result.get('faces', []))} faces detected")
