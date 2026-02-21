from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from app.models.participant import Participant
from app.models.session import Session

participants_bp = Blueprint('participants', __name__)


@participants_bp.route('/<participant_id>', methods=['GET'])
@jwt_required()
def get_participant(participant_id):
    """Get participant information"""
    try:
        participant = Participant.query.get_or_404(participant_id)
        
        return jsonify({
            'participant': participant.to_dict(),
            'session': participant.session.to_dict() if participant.session else None
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@participants_bp.route('/<participant_id>', methods=['PUT'])
@jwt_required()
def update_participant(participant_id):
    """Update participant information"""
    try:
        identity = get_jwt_identity()
        
        # Verify the requester is the participant or session host
        participant = Participant.query.get_or_404(participant_id)
        session = Session.query.get(participant.session_id)
        
        if identity.get('participant_id') != participant_id and identity.get('role') != 'host':
            return jsonify({'error': 'Unauthorized'}), 403
        
        data = request.get_json()
        
        # Update allowed fields
        if 'name' in data:
            participant.name = data['name']
        if 'role' in data:
            # Only host can change role
            if identity.get('role') == 'host':
                participant.role = data['role']
        
        db.session.commit()
        
        return jsonify({'participant': participant.to_dict()})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@participants_bp.route('/<participant_id>', methods=['DELETE'])
@jwt_required()
def remove_participant(participant_id):
    """Remove participant from session"""
    try:
        identity = get_jwt_identity()
        
        participant = Participant.query.get_or_404(participant_id)
        
        # Only host or the participant themselves can remove
        session = Session.query.get(participant.session_id)
        if identity.get('role') != 'host' and identity.get('participant_id') != participant_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Soft delete - mark as inactive
        participant.is_active = False
        db.session.commit()
        
        return jsonify({'message': 'Participant removed successfully'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@participants_bp.route('/<participant_id>/consent', methods=['PUT'])
@jwt_required()
def update_consent(participant_id):
    """Update participant consent status"""
    try:
        identity = get_jwt_identity()
        
        # Participant can update their own consent, or host can update any
        if identity.get('participant_id') != participant_id and identity.get('role') != 'host':
            return jsonify({'error': 'Unauthorized'}), 403
        
        participant = Participant.query.get_or_404(participant_id)
        data = request.get_json()
        
        if 'consent_given' in data:
            participant.consent_given = data['consent_given']
        
        db.session.commit()
        
        return jsonify({
            'participant_id': participant_id,
            'consent_given': participant.consent_given
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@participants_bp.route('/session/<session_id>', methods=['GET'])
@jwt_required()
def get_session_participants(session_id):
    """Get all participants in a session"""
    try:
        identity = get_jwt_identity()
        
        # Verify access to session
        if identity.get('session_id') != session_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        session = Session.query.get_or_404(session_id)
        participants = [p.to_dict() for p in session.participants if p.is_active]
        
        return jsonify({
            'session_id': session_id,
            'participants': participants,
            'count': len(participants)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@participants_bp.route('/<participant_id>/emotion-history', methods=['GET'])
@jwt_required()
def get_participant_emotion_history(participant_id):
    """Get emotion history for a participant"""
    try:
        identity = get_jwt_identity()
        
        participant = Participant.query.get_or_404(participant_id)
        
        # Verify access
        if identity.get('session_id') != participant.session_id:
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Get query parameters
        limit = request.args.get('limit', 100, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        from app.models.emotion_data import EmotionData
        
        emotion_history = EmotionData.query.filter(
            EmotionData.participant_id == participant_id
        ).order_by(
            EmotionData.timestamp.desc()
        ).offset(offset).limit(limit).all()
        
        return jsonify({
            'participant_id': participant_id,
            'emotions': [e.to_dict() for e in emotion_history],
            'count': len(emotion_history)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500
