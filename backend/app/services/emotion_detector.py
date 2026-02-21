import torch
import torch.nn as nn
import torchvision.transforms as transforms
import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from collections import deque
import threading
import time

logger = logging.getLogger(__name__)


class EmotionCNN(nn.Module):
    """Lightweight CNN for emotion recognition"""

    def __init__(self, num_emotions=8, num_meta_states=2):
        super(EmotionCNN, self).__init__()

        # Feature extraction backbone
        self.features = nn.Sequential(
            # Block 1
            nn.Conv2d(3, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.25),

            # Block 2
            nn.Conv2d(32, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.25),

            # Block 3
            nn.Conv2d(64, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.25),

            # Block 4
            nn.Conv2d(128, 256, 3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Dropout2d(0.25),
        )

        # Global average pooling
        self.gap = nn.AdaptiveAvgPool2d(1)

        # Classification heads
        self.emotion_classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(128, num_emotions)
        )

        self.meta_classifier = nn.Sequential(
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(64, num_meta_states)
        )

    def forward(self, x):
        features = self.features(x)
        features = self.gap(features).squeeze()

        if len(features.shape) == 1:  # Single sample
            features = features.unsqueeze(0)

        emotions = torch.softmax(self.emotion_classifier(features), dim=1)
        meta_states = torch.sigmoid(self.meta_classifier(features))

        return emotions, meta_states


class TemporalSmoother:
    """Temporal smoothing for emotion predictions"""

    def __init__(self, window_size=5, alpha=0.3):
        self.window_size = window_size
        self.alpha = alpha  # EMA factor
        self.history = {}

    def smooth(self, participant_id: str, predictions: Dict[str, float]) -> Dict[str, float]:
        """Apply temporal smoothing to predictions"""

        if participant_id not in self.history:
            self.history[participant_id] = {
                'emotions': deque(maxlen=self.window_size),
                'meta_states': deque(maxlen=self.window_size),
                'ema_emotions': None,
                'ema_meta': None
            }

        history = self.history[participant_id]

        # Extract current predictions
        current_emotions = {k: v for k, v in predictions.items()
                            if k in ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust', 'fear', 'contempt']}
        current_meta = {k: v for k, v in predictions.items()
                        if k in ['engagement', 'confusion']}

        # Add to history
        history['emotions'].append(current_emotions)
        history['meta_states'].append(current_meta)

        # Apply EMA smoothing
        if history['ema_emotions'] is None:
            history['ema_emotions'] = current_emotions
            history['ema_meta'] = current_meta
        else:
            # Update EMA
            for key in current_emotions:
                history['ema_emotions'][key] = (
                        self.alpha * current_emotions[key] +
                        (1 - self.alpha) * history['ema_emotions'][key]
                )

            for key in current_meta:
                history['ema_meta'][key] = (
                        self.alpha * current_meta[key] +
                        (1 - self.alpha) * history['ema_meta'][key]
                )

        # Combine smoothed predictions
        smoothed = {**history['ema_emotions'], **history['ema_meta']}

        # Add confidence based on consistency
        if len(history['emotions']) >= 2:
            # Calculate variance across recent predictions
            variances = []
            for key in current_emotions:
                recent_values = [pred[key] for pred in list(history['emotions'])[-3:]]
                if len(recent_values) > 1:
                    variance = np.var(recent_values)
                    variances.append(variance)

            avg_variance = np.mean(variances) if variances else 0
            confidence = max(0.5, 1.0 - avg_variance * 5)  # Inverse relationship
            smoothed['confidence'] = confidence
        else:
            smoothed['confidence'] = 0.8

        return smoothed


class EmotionDetector:
    """Main emotion detection service"""

    EMOTION_LABELS = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust', 'fear', 'contempt']
    META_LABELS = ['engagement', 'confusion']

    def __init__(self, model_path=None, device='auto', enable_temporal=True):
        # Device setup
        if device == 'auto':
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        else:
            self.device = torch.device(device)

        logger.info(f"Using device: {self.device}")

        # Load model
        self.model = EmotionCNN(len(self.EMOTION_LABELS), len(self.META_LABELS))

        if model_path:
            try:
                checkpoint = torch.load(model_path, map_location=self.device)
                self.model.load_state_dict(checkpoint['model_state_dict'])
                logger.info(f"Loaded model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
                logger.info("Using randomly initialized model")
        else:
            logger.info("Using randomly initialized model")

        self.model.to(self.device)
        self.model.eval()

        # Preprocessing
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

        # Temporal smoothing
        self.enable_temporal = enable_temporal
        if enable_temporal:
            self.temporal_smoother = TemporalSmoother()

        # Threading for batch processing
        self.batch_lock = threading.Lock()
        self.batch_queue = []
        self.batch_results = {}

    def predict_single(self, face_image: np.ndarray, participant_id: str = None) -> Dict[str, float]:
        """
        Predict emotions for a single face image

        Args:
            face_image: Aligned face crop (BGR format)
            participant_id: ID for temporal smoothing

        Returns:
            Dictionary with emotion probabilities and meta-states
        """
        try:
            # Preprocess image
            if face_image.shape[2] == 3:  # BGR to RGB
                face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)

            # Apply transforms
            input_tensor = self.transform(face_image).unsqueeze(0).to(self.device)

            # Inference
            with torch.no_grad():
                emotions, meta_states = self.model(input_tensor)

            # Convert to numpy
            emotions = emotions.cpu().numpy()[0]
            meta_states = meta_states.cpu().numpy()[0]

            # Create predictions dictionary
            predictions = {}

            # Add emotion probabilities
            for i, label in enumerate(self.EMOTION_LABELS):
                predictions[label] = float(emotions[i])

            # Add meta-state probabilities
            for i, label in enumerate(self.META_LABELS):
                predictions[label] = float(meta_states[i])

            # Apply temporal smoothing if enabled
            if self.enable_temporal and participant_id:
                predictions = self.temporal_smoother.smooth(participant_id, predictions)
            else:
                predictions['confidence'] = float(np.max(emotions))

            return predictions

        except Exception as e:
            logger.error(f"Emotion prediction error: {e}")
            return self._get_default_predictions()

    def predict_batch(self, face_images: List[np.ndarray], participant_ids: List[str] = None) -> List[Dict[str, float]]:
        """
        Predict emotions for a batch of face images

        Args:
            face_images: List of aligned face crops
            participant_ids: List of participant IDs for temporal smoothing

        Returns:
            List of prediction dictionaries
        """
        if not face_images:
            return []

        try:
            # Preprocess batch
            batch_tensors = []
            valid_indices = []

            for i, face_image in enumerate(face_images):
                try:
                    if face_image.shape[2] == 3:
                        face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)

                    tensor = self.transform(face_image)
                    batch_tensors.append(tensor)
                    valid_indices.append(i)
                except Exception as e:
                    logger.warning(f"Failed to preprocess image {i}: {e}")

            if not batch_tensors:
                return [self._get_default_predictions() for _ in face_images]

            # Create batch tensor
            batch_tensor = torch.stack(batch_tensors).to(self.device)

            # Inference
            with torch.no_grad():
                emotions_batch, meta_states_batch = self.model(batch_tensor)

            # Convert results
            emotions_batch = emotions_batch.cpu().numpy()
            meta_states_batch = meta_states_batch.cpu().numpy()

            # Process results
            results = []
            valid_idx = 0

            for i in range(len(face_images)):
                if i in valid_indices:
                    # Create predictions dictionary
                    predictions = {}

                    emotions = emotions_batch[valid_idx]
                    meta_states = meta_states_batch[valid_idx]

                    for j, label in enumerate(self.EMOTION_LABELS):
                        predictions[label] = float(emotions[j])

                    for j, label in enumerate(self.META_LABELS):
                        predictions[label] = float(meta_states[j])

                    # Apply temporal smoothing
                    if self.enable_temporal and participant_ids and i < len(participant_ids):
                        predictions = self.temporal_smoother.smooth(participant_ids[i], predictions)
                    else:
                        predictions['confidence'] = float(np.max(emotions))

                    results.append(predictions)
                    valid_idx += 1
                else:
                    results.append(self._get_default_predictions())

            return results

        except Exception as e:
            logger.error(f"Batch emotion prediction error: {e}")
            return [self._get_default_predictions() for _ in face_images]

    def _get_default_predictions(self) -> Dict[str, float]:
        """Return default predictions when inference fails"""
        predictions = {}

        # Neutral emotion as default
        for label in self.EMOTION_LABELS:
            predictions[label] = 1.0 if label == 'neutral' else 0.0

        for label in self.META_LABELS:
            predictions[label] = 0.5

        predictions['confidence'] = 0.0

        return predictions

    def get_dominant_emotion(self, predictions: Dict[str, float]) -> Tuple[str, float]:
        """Get the dominant emotion from predictions"""
        emotion_probs = {k: v for k, v in predictions.items() if k in self.EMOTION_LABELS}
        dominant_emotion = max(emotion_probs.items(), key=lambda x: x[1])
        return dominant_emotion

    def calculate_valence_arousal(self, predictions: Dict[str, float]) -> Tuple[float, float]:
        """
        Calculate valence and arousal from emotion predictions

        Returns:
            Tuple of (valence, arousal) values between -1 and 1
        """
        # Valence mapping (negative to positive emotions)
        valence_map = {
            'happy': 0.8, 'surprise': 0.4, 'neutral': 0.0,
            'sad': -0.6, 'angry': -0.7, 'disgust': -0.8,
            'fear': -0.5, 'contempt': -0.4
        }

        # Arousal mapping (low to high activation)
        arousal_map = {
            'neutral': 0.0, 'sad': 0.2, 'contempt': 0.3,
            'disgust': 0.5, 'happy': 0.6, 'fear': 0.7,
            'angry': 0.8, 'surprise': 0.9
        }

        valence = sum(predictions[emotion] * valence_map[emotion]
                      for emotion in self.EMOTION_LABELS if emotion in predictions)
        arousal = sum(predictions[emotion] * arousal_map[emotion]
                      for emotion in self.EMOTION_LABELS if emotion in predictions)

        return valence, arousal
