from app import db
from datetime import datetime, timedelta
import uuid


class Session(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    host_id = db.Column(db.String(36), nullable=False)
    secret_key = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, default=lambda: datetime.utcnow() + timedelta(hours=24))
    is_active = db.Column(db.Boolean, default=True)
    privacy_mode = db.Column(db.String(20), default='ephemeral')  # ephemeral, minimal, full
    consent_required = db.Column(db.Boolean, default=True)

    # Relationships
    participants = db.relationship('Participant', backref='session', lazy=True, cascade='all, delete-orphan')
    emotion_data = db.relationship('EmotionData', backref='session', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'is_active': self.is_active,
            'privacy_mode': self.privacy_mode,
            'consent_required': self.consent_required,
            'participant_count': len(self.participants)
        }
