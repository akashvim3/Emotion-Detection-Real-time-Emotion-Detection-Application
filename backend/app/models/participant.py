from app import db
from datetime import datetime
import uuid


class Participant(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = db.Column(db.String(36), db.ForeignKey('session.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), default='participant')  # host, participant, viewer
    socket_id = db.Column(db.String(100))
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    consent_given = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    face_id = db.Column(db.String(36))  # For face tracking consistency

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'role': self.role,
            'joined_at': self.joined_at.isoformat(),
            'consent_given': self.consent_given,
            'is_active': self.is_active
        }
