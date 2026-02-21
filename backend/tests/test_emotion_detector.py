import unittest
import numpy as np
import cv2
from unittest.mock import patch, MagicMock
import tempfile
import os

from app.services.emotion_detector import EmotionDetector, EmotionCNN, TemporalSmoother
from app.services.face_detector import FaceDetector


class TestEmotionDetector(unittest.TestCase):
    """Test cases for emotion detection functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.detector = EmotionDetector(model_path=None, device='cpu')
        self.test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)

    def test_model_initialization(self):
        """Test model initialization"""
        self.assertIsNotNone(self.detector.model)
        self.assertEqual(str(self.detector.device), 'cpu')

    def test_predict_single(self):
        """Test single image prediction"""
        predictions = self.detector.predict_single(self.test_image)

        # Check structure
        self.assertIsInstance(predictions, dict)
        self.assertIn('confidence', predictions)

        # Check emotion labels
        expected_emotions = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust', 'fear', 'contempt']
        for emotion in expected_emotions:
            self.assertIn(emotion, predictions)
            self.assertGreaterEqual(predictions[emotion], 0)
            self.assertLessEqual(predictions[emotion], 1)

        # Check meta-states
        self.assertIn('engagement', predictions)
        self.assertIn('confusion', predictions)

    def test_predict_batch(self):
        """Test batch prediction"""
        batch_images = [self.test_image, self.test_image, self.test_image]
        predictions = self.detector.predict_batch(batch_images)

        self.assertEqual(len(predictions), 3)
        for pred in predictions:
            self.assertIsInstance(pred, dict)
            self.assertIn('confidence', pred)

    def test_get_dominant_emotion(self):
        """Test dominant emotion extraction"""
        mock_predictions = {
            'neutral': 0.1,
            'happy': 0.7,
            'sad': 0.1,
            'angry': 0.05,
            'surprise': 0.05,
            'disgust': 0.0,
            'fear': 0.0,
            'contempt': 0.0
        }

        dominant_emotion, confidence = self.detector.get_dominant_emotion(mock_predictions)
        self.assertEqual(dominant_emotion, 'happy')
        self.assertEqual(confidence, 0.7)

    def test_calculate_valence_arousal(self):
        """Test valence and arousal calculation"""
        mock_predictions = {
            'neutral': 0.0,
            'happy': 1.0,
            'sad': 0.0,
            'angry': 0.0,
            'surprise': 0.0,
            'disgust': 0.0,
            'fear': 0.0,
            'contempt': 0.0
        }

        valence, arousal = self.detector.calculate_valence_arousal(mock_predictions)
        self.assertGreater(valence, 0)  # Happy should have positive valence
        self.assertGreater(arousal, 0)  # Happy should have positive arousal

    def test_temporal_smoother(self):
        """Test temporal smoothing functionality"""
        smoother = TemporalSmoother(window_size=3, alpha=0.5)

        # First prediction
        pred1 = {'happy': 0.8, 'sad': 0.1, 'neutral': 0.1, 'engagement': 0.7}
        smoothed1 = smoother.smooth('participant_1', pred1)
        self.assertIn('confidence', smoothed1)

        # Second prediction (should be smoothed)
        pred2 = {'happy': 0.6, 'sad': 0.2, 'neutral': 0.2, 'engagement': 0.5}
        smoothed2 = smoother.smooth('participant_1', pred2)

        # Smoothed values should be between original predictions
        self.assertLess(smoothed2['happy'], pred1['happy'])
        self.assertGreater(smoothed2['happy'], pred2['happy'])


class TestFaceDetector(unittest.TestCase):
    """Test cases for face detection functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.detector = FaceDetector('opencv')  # Use OpenCV for testing (faster)
        self.test_image = self.create_test_image_with_face()

    def create_test_image_with_face(self):
        """Create a synthetic test image with a face-like pattern"""
        img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

        # Add a simple face-like rectangle
        cv2.rectangle(img, (200, 150), (400, 350), (200, 180, 160), -1)
        cv2.rectangle(img, (230, 200), (250, 220), (50, 50, 50), -1)  # Eye
        cv2.rectangle(img, (350, 200), (370, 220), (50, 50, 50), -1)  # Eye
        cv2.rectangle(img, (280, 280), (320, 300), (100, 50, 50), -1)  # Mouth

        return img

    def test_detect_faces(self):
        """Test face detection"""
        faces = self.detector.detect_faces(self.test_image)

        self.assertIsInstance(faces, list)
        # Note: OpenCV might not detect our simple synthetic face
        # This test mainly checks that the function runs without error

    def test_align_face(self):
        """Test face alignment"""
        # Create mock face data
        face_data = {
            'bbox': [200, 150, 400, 350],
            'landmarks': None,
            'confidence': 0.9
        }

        aligned_face = self.detector.align_face(self.test_image, face_data)

        if aligned_face is not None:
            self.assertEqual(aligned_face.shape[:2], (224, 224))

    def test_calculate_iou(self):
        """Test IoU calculation"""
        bbox1 = [100, 100, 200, 200]
        bbox2 = [150, 150, 250, 250]

        iou = self.detector._calculate_iou(bbox1, bbox2)

        self.assertGreaterEqual(iou, 0)
        self.assertLessEqual(iou, 1)
        self.assertGreater(iou, 0)  # These boxes should overlap

    def test_track_faces(self):
        """Test face tracking"""
        prev_faces = [
            {'bbox': [100, 100, 200, 200], 'confidence': 0.9, 'track_id': 0}
        ]

        curr_faces = [
            {'bbox': [105, 105, 205, 205], 'confidence': 0.8}  # Slightly moved
        ]

        tracked_faces = self.detector.track_faces(prev_faces, curr_faces, threshold=0.3)

        self.assertEqual(len(tracked_faces), 1)
        self.assertEqual(tracked_faces[0]['track_id'], 0)  # Should maintain same ID


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete pipeline"""

    def setUp(self):
        """Set up test fixtures"""
        self.face_detector = FaceDetector('opencv')
        self.emotion_detector = EmotionDetector(model_path=None, device='cpu')
        self.test_image = self.create_test_image()

    def create_test_image(self):
        """Create a test image"""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    def test_end_to_end_pipeline(self):
        """Test the complete detection pipeline"""
        # Detect faces
        faces = self.face_detector.detect_faces(self.test_image)

        # Process each face
        results = []
        for face in faces:
            # Align face
            face_crop = self.face_detector.align_face(self.test_image, face)

            if face_crop is not None:
                # Detect emotions
                emotions = self.emotion_detector.predict_single(face_crop)

                results.append({
                    'face': face,
                    'emotions': emotions
                })

        # Test should complete without errors
        self.assertIsInstance(results, list)


class TestAPIEndpoints(unittest.TestCase):
    """Test API endpoints"""

    def setUp(self):
        """Set up test client"""
        os.environ['FLASK_ENV'] = 'testing'
        from app import create_app
        from app import db

        self.app = create_app()
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()

        db.create_all()

    def tearDown(self):
        """Clean up after tests"""
        from app import db
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_create_session(self):
        """Test session creation endpoint"""
        response = self.client.post('/api/sessions',
                                    json={
                                        'name': 'Test Session',
                                        'host_name': 'Test Host'
                                    })

        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertIn('session', data)
        self.assertIn('host', data)
        self.assertIn('access_token', data)

    def test_get_session(self):
        """Test get session endpoint"""
        # First create a session
        create_response = self.client.post('/api/sessions',
                                           json={
                                               'name': 'Test Session',
                                               'host_name': 'Test Host'
                                           })

        session_data = create_response.get_json()
        session_id = session_data['session']['id']

        # Then get the session
        response = self.client.get(f'/api/sessions/{session_id}')

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('session', data)
        self.assertIn('participants', data)

    def test_join_session(self):
        """Test joining a session"""
        # Create a session first
        create_response = self.client.post('/api/sessions',
                                           json={
                                               'name': 'Test Session',
                                               'host_name': 'Test Host'
                                           })

        session_data = create_response.get_json()
        session_id = session_data['session']['id']
        secret_key = session_data['secret_key']

        # Join the session
        response = self.client.post(f'/api/sessions/{session_id}/participants',
                                    json={
                                        'name': 'Test Participant',
                                        'secret': secret_key
                                    })

        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertIn('participant', data)
        self.assertIn('access_token', data)


if __name__ == '__main__':
    unittest.main()
