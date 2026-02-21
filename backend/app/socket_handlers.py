from flask_socketio import emit, join_room, leave_room, disconnect
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app import db, socketio
from app.models.session import Session
from app.models.participant import Participant
from app.models.emotion_data import EmotionData
from app.services.inference_worker import InferenceManager
import logging
import json
import time
from datetime import datetime

logger = logging.getLogger(__name__)

# Global inference manager
inference_manager = None


def init_inference_manager():
    global inference_manager
    if inference_manager is None:
        inference_manager = InferenceManager(
            num_workers=2,
            result_callback=handle_inference_result
        )
        inference_manager.start()


def handle_inference_result(result):
    """Callback for inference results"""
    try:
        session_id = result['session_id']
        participant_id = result['participant_id']

        # Emit to session room
        socketio.emit('prediction', result, room=f'session_{session_id}')

        # Store emotion data if privacy settings allow
        session = Session.query.get(session_id)
        if session and session.privacy_mode in ['minimal', 'full']:
            for face_data in result.get('faces', []):
                emotions = face_data.get('emotions', {})

                emotion_record = EmotionData(
                    session_id=session_id,
                    participant_id=participant_id,
                    timestamp=datetime.utcnow(),
                    neutral=emotions.get('neutral', 0.0),
                    happy=emotions.get('happy', 0.0),
                    sad=emotions.get('sad', 0.0),
                    angry=emotions.get('angry', 0.0),
                    surprise=emotions.get('surprise', 0.0),
                    disgust=emotions.get('disgust', 0.0),
                    fear=emotions.get('fear', 0.0),
                    contempt=emotions.get('contempt', 0.0),
                    engagement=emotions.get('engagement', 0.0),
                    confusion=emotions.get('confusion', 0.0),
                    confidence=emotions.get('confidence', 0.0),
                    face_bbox=json.dumps(face_data.get('bbox', []))
                )

                db.session.add(emotion_record)

            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Failed to store emotion data: {e}")
                db.session.rollback()

    except Exception as e:
        logger.error(f"Error handling inference result: {e}")


def register_socket_handlers(socketio):
    """Register all socket event handlers"""

    @socketio.on('connect')
    def handle_connect(auth):
        """Handle client connection"""
        try:
            # Initialize inference manager
            init_inference_manager()

            logger.info(f"Client connected: {auth}")
            emit('connected', {'status': 'Connected to emotion detection server'})
        except Exception as e:
            logger.error(f"Connection error: {e}")
            disconnect()

    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle client disconnection"""
        logger.info("Client disconnected")

    @socketio.on('join_session')
    def handle_join_session(data):
        """Join a session room"""
        try:
            session_id = data['session_id']
            participant_id = data['participant_id']
            token = data.get('token')

            # Verify session exists
            session = Session.query.get(session_id)
            if not session or not session.is_active:
                emit('error', {'message': 'Session not found or inactive'})
                return

            # Verify participant
            participant = Participant.query.filter_by(
                id=participant_id,
                session_id=session_id
            ).first()

            if not participant:
                emit('error', {'message': 'Participant not found'})
                return

            # Update participant socket ID
            from flask import request
            participant.socket_id = request.sid
            db.session.commit()

            # Join session room
            join_room(f'session_{session_id}')

            # Notify others
            emit('participant_joined', {
                'participant': participant.to_dict()
            }, room=f'session_{session_id}', include_self=False)

            # Send current session state
            participants = [p.to_dict() for p in session.participants if p.is_active]
            emit('session_state', {
                'session': session.to_dict(),
                'participants': participants
            })

            logger.info(f"Participant {participant_id} joined session {session_id}")

        except Exception as e:
            logger.error(f"Error joining session: {e}")
            emit('error', {'message': 'Failed to join session'})

    @socketio.on('leave_session')
    def handle_leave_session(data):
        """Leave a session room"""
        try:
            session_id = data['session_id']
            participant_id = data['participant_id']

            # Update participant status
            participant = Participant.query.filter_by(
                id=participant_id,
                session_id=session_id
            ).first()

            if participant:
                participant.is_active = False
                participant.socket_id = None
                db.session.commit()

                # Notify others
                emit('participant_left', {
                    'participant_id': participant_id
                }, room=f'session_{session_id}', include_self=False)

            # Leave room
            leave_room(f'session_{session_id}')

            logger.info(f"Participant {participant_id} left session {session_id}")

        except Exception as e:
            logger.error(f"Error leaving session: {e}")

    @socketio.on('frame')
    def handle_frame(data):
        """Handle video frame for processing"""
        try:
            session_id = data['session_id']
            participant_id = data['participant_id']
            frame_data = data['frame']
            timestamp = data.get('timestamp', time.time())

            # Verify session and participant
            session = Session.query.get(session_id)
            if not session or not session.is_active:
                emit('error', {'message': 'Session not found or inactive'})
                return

            participant = Participant.query.filter_by(
                id=participant_id,
                session_id=session_id,
                is_active=True
            ).first()

            if not participant:
                emit('error', {'message': 'Participant not found or inactive'})
                return

            # Check consent
            if session.consent_required and not participant.consent_given:
                emit('error', {'message': 'Consent required for emotion detection'})
                return

            # Submit frame to inference manager
            frame_request = {
                'session_id': session_id,
                'participant_id': participant_id,
                'frame': frame_data,
                'timestamp': timestamp,
                'frame_id': f"{participant_id}_{int(timestamp * 1000)}"
            }

            success = inference_manager.submit_frame(frame_request)
            if not success:
                emit('error', {'message': 'Processing queue full, please try again'})

        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            emit('error', {'message': 'Frame processing failed'})

    @socketio.on('give_consent')
    def handle_give_consent(data):
        """Handle consent for emotion detection"""
        try:
            session_id = data['session_id']
            participant_id = data['participant_id']
            consent = data['consent']

            participant = Participant.query.filter_by(
                id=participant_id,
                session_id=session_id
            ).first()

            if participant:
                participant.consent_given = consent
                db.session.commit()

                emit('consent_updated', {
                    'participant_id': participant_id,
                    'consent': consent
                }, room=f'session_{session_id}')

                logger.info(f"Participant {participant_id} consent: {consent}")

        except Exception as e:
            logger.error(f"Error updating consent: {e}")

    @socketio.on('request_statistics')
    def handle_request_statistics(data):
        """Send inference statistics"""
        try:
            if inference_manager:
                stats = inference_manager.get_statistics()
                emit('statistics', stats)
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")

    @socketio.on('webrtc_signal')
    def handle_webrtc_signal(data):
        """Handle WebRTC signaling"""
        try:
            session_id = data['session_id']
            target_participant = data.get('target')
            signal_data = data['signal']

            # Forward signal to target participant or broadcast to session
            if target_participant:
                # Find target participant's socket
                participant = Participant.query.filter_by(
                    id=target_participant,
                    session_id=session_id,
                    is_active=True
                ).first()

                if participant and participant.socket_id:
                    socketio.emit('webrtc_signal', {
                        'from': data['from'],
                        'signal': signal_data
                    }, room=participant.socket_id)
            else:
                # Broadcast to session
                emit('webrtc_signal', {
                    'from': data['from'],
                    'signal': signal_data
                }, room=f'session_{session_id}', include_self=False)

        except Exception as e:
            logger.error(f"WebRTC signaling error: {e}")
