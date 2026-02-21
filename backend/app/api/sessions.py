from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, create_access_token, get_jwt_identity
from app import db
from app.models.session import Session
from app.models.participant import Participant
from app.utils.security import generate_session_secret, hash_secret
import uuid
from datetime import datetime, timedelta

sessions_bp = Blueprint('sessions', __name__)


@sessions_bp.route('', methods=['POST'])
def create_session():
    """Create a new emotion detection session"""
    try:
        data = request.get_json()

        if not data or 'name' not in data:
            return jsonify({'error': 'Session name is required'}), 400

        # Generate session
        session_id = str(uuid.uuid4())
        secret_key = generate_session_secret()
        host_id = str(uuid.uuid4())

        session = Session(
            id=session_id,
            name=data['name'],
            host_id=host_id,
            secret_key=hash_secret(secret_key),
            privacy_mode=data.get('privacy_mode', 'ephemeral'),
            consent_required=data.get('consent_required', True)
        )

        # Create host participant
        host = Participant(
            id=host_id,
            session_id=session_id,
            name=data.get('host_name', 'Host'),
            role='host',
            consent_given=True
        )

        db.session.add(session)
        db.session.add(host)
        db.session.commit()

        # Create access token
        access_token = create_access_token(
            identity={'session_id': session_id, 'participant_id': host_id, 'role': 'host'}
        )

        return jsonify({
            'session': session.to_dict(),
            'host': host.to_dict(),
            'secret_key': secret_key,  # Only returned on creation
            'access_token': access_token
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sessions_bp.route('/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get session information"""
    try:
        session = Session.query.get_or_404(session_id)

        participants = [p.to_dict() for p in session.participants if p.is_active]

        return jsonify({
            'session': session.to_dict(),
            'participants': participants
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@sessions_bp.route('/<session_id>', methods=['PUT'])
@jwt_required()
def update_session(session_id):
    """Update session settings"""
    try:
        identity = get_jwt_identity()
        if identity['session_id'] != session_id or identity['role'] != 'host':
            return jsonify({'error': 'Unauthorized'}), 403

        session = Session.query.get_or_404(session_id)
        data = request.get_json()

        # Update allowed fields
        if 'name' in data:
            session.name = data['name']
        if 'privacy_mode' in data:
            session.privacy_mode = data['privacy_mode']
        if 'consent_required' in data:
            session.consent_required = data['consent_required']

        db.session.commit()

        return jsonify({'session': session.to_dict()})

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sessions_bp.route('/<session_id>', methods=['DELETE'])
@jwt_required()
def delete_session(session_id):
    """Delete/end session"""
    try:
        identity = get_jwt_identity()
        if identity['session_id'] != session_id or identity['role'] != 'host':
            return jsonify({'error': 'Unauthorized'}), 403

        session = Session.query.get_or_404(session_id)
        session.is_active = False

        # Deactivate all participants
        for participant in session.participants:
            participant.is_active = False

        db.session.commit()

        return jsonify({'message': 'Session ended'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sessions_bp.route('/<session_id>/participants', methods=['POST'])
def join_session(session_id):
    """Join session as participant"""
    try:
        data = request.get_json()

        if not data or 'name' not in data or 'secret' not in data:
            return jsonify({'error': 'Name and session secret are required'}), 400

        session = Session.query.get_or_404(session_id)

        if not session.is_active:
            return jsonify({'error': 'Session is not active'}), 400

        # Verify secret
        from app.utils.security import verify_secret
        if not verify_secret(data['secret'], session.secret_key):
            return jsonify({'error': 'Invalid session secret'}), 401

        # Create participant
        participant = Participant(
            session_id=session_id,
            name=data['name'],
            role=data.get('role', 'participant')
        )

        db.session.add(participant)
        db.session.commit()

        # Create access token
        access_token = create_access_token(
            identity={'session_id': session_id, 'participant_id': participant.id, 'role': participant.role}
        )

        return jsonify({
            'participant': participant.to_dict(),
            'session': session.to_dict(),
            'access_token': access_token
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@sessions_bp.route('/<session_id>/analytics', methods=['GET'])
@jwt_required()
def get_session_analytics(session_id):
    """Get session emotion analytics"""
    try:
        identity = get_jwt_identity()
        if identity['session_id'] != session_id:
            return jsonify({'error': 'Unauthorized'}), 403

        session = Session.query.get_or_404(session_id)

        # Get emotion data
        from sqlalchemy import func
        from app.models.emotion_data import EmotionData

        # Aggregate emotions by participant
        participant_emotions = db.session.query(
            EmotionData.participant_id,
            func.avg(EmotionData.happy).label('avg_happy'),
            func.avg(EmotionData.sad).label('avg_sad'),
            func.avg(EmotionData.angry).label('avg_angry'),
            func.avg(EmotionData.neutral).label('avg_neutral'),
            func.avg(EmotionData.surprise).label('avg_surprise'),
            func.avg(EmotionData.engagement).label('avg_engagement'),
            func.count(EmotionData.id).label('data_points')
        ).filter(
            EmotionData.session_id == session_id
        ).group_by(EmotionData.participant_id).all()

        # Timeline data (last 100 data points)
        timeline_data = EmotionData.query.filter(
            EmotionData.session_id == session_id
        ).order_by(EmotionData.timestamp.desc()).limit(100).all()

        analytics = {
            'participant_summaries': [],
            'timeline': [data.to_dict() for data in reversed(timeline_data)],
            'session_summary': {
                'total_data_points': sum(p.data_points for p in participant_emotions),
                'avg_engagement': sum(p.avg_engagement for p in participant_emotions) / len(
                    participant_emotions) if participant_emotions else 0,
                'dominant_emotion': 'neutral'  # Calculate based on aggregates
            }
        }

        for p_data in participant_emotions:
            participant = Participant.query.get(p_data.participant_id)
            if participant:
                analytics['participant_summaries'].append({
                    'participant': participant.to_dict(),
                    'averages': {
                        'happy': float(p_data.avg_happy or 0),
                        'sad': float(p_data.avg_sad or 0),
                        'angry': float(p_data.avg_angry or 0),
                        'neutral': float(p_data.avg_neutral or 0),
                        'surprise': float(p_data.avg_surprise or 0),
                        'engagement': float(p_data.avg_engagement or 0)
                    },
                    'data_points': p_data.data_points
                })

        return jsonify(analytics)

    except Exception as e:
        return jsonify({'error': str(e)}), 500
