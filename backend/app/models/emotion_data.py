from app import db
from datetime import datetime


class EmotionData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), db.ForeignKey('session.id'), nullable=False)
    participant_id = db.Column(db.String(36), db.ForeignKey('participant.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # Emotion predictions
    neutral = db.Column(db.Float, default=0.0)
    happy = db.Column(db.Float, default=0.0)
    sad = db.Column(db.Float, default=0.0)
    angry = db.Column(db.Float, default=0.0)
    surprise = db.Column(db.Float, default=0.0)
    disgust = db.Column(db.Float, default=0.0)
    fear = db.Column(db.Float, default=0.0)
    contempt = db.Column(db.Float, default=0.0)

    # Meta-states
    engagement = db.Column(db.Float, default=0.0)
    confusion = db.Column(db.Float, default=0.0)

    # Technical data
    confidence = db.Column(db.Float, default=0.0)
    face_bbox = db.Column(db.Text)  # JSON string of bounding box coordinates

    # Privacy: only store if permitted
    raw_features = db.Column(db.Text)  # Encrypted face embeddings if allowed

    def to_dict(self):
        return {
            'id': self.id,
            'participant_id': self.participant_id,
            'timestamp': self.timestamp.isoformat(),
            'emotions': {
                'neutral': self.neutral,
                'happy': self.happy,
                'sad': self.sad,
                'angry': self.angry,
                'surprise': self.surprise,
                'disgust': self.disgust,
                'fear': self.fear,
                'contempt': self.contempt
            },
            'meta_states': {
                'engagement': self.engagement,
                'confusion': self.confusion
            },
            'confidence': self.confidence,
            'face_bbox': self.face_bbox
        }
