import re
from typing import Any, Dict, List, Optional, Union
from werkzeug.datastructures import FileStorage
import magic
from PIL import Image
import io
import logging

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom validation exception"""
    pass


class Validator:
    """Data validation utilities"""

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    @staticmethod
    def validate_session_name(name: str) -> bool:
        """Validate session name"""
        if not name or not isinstance(name, str):
            return False

        # Length check
        if len(name.strip()) < 3 or len(name.strip()) > 100:
            return False

        # Character check (allow alphanumeric, spaces, hyphens, underscores)
        pattern = r'^[a-zA-Z0-9\s\-_]+$'
        return bool(re.match(pattern, name.strip()))

    @staticmethod
    def validate_participant_name(name: str) -> bool:
        """Validate participant name"""
        if not name or not isinstance(name, str):
            return False

        # Length check
        if len(name.strip()) < 1 or len(name.strip()) > 50:
            return False

        # Character check
        pattern = r'^[a-zA-Z0-9\s\-_.]+$'
        return bool(re.match(pattern, name.strip()))

    @staticmethod
    def validate_uuid(uuid_string: str) -> bool:
        """Validate UUID format"""
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(pattern, uuid_string, re.IGNORECASE))

    @staticmethod
    def validate_session_secret(secret: str) -> bool:
        """Validate session secret format"""
        if not secret or not isinstance(secret, str):
            return False

        # Length check (URL-safe base64 typically 32+ chars for good entropy)
        if len(secret) < 20:
            return False

        # Character check (URL-safe base64)
        pattern = r'^[A-Za-z0-9\-_]+$'
        return bool(re.match(pattern, secret))

    @staticmethod
    def validate_privacy_mode(mode: str) -> bool:
        """Validate privacy mode setting"""
        valid_modes = ['ephemeral', 'minimal', 'full']
        return mode in valid_modes

    @staticmethod
    def validate_participant_role(role: str) -> bool:
        """Validate participant role"""
        valid_roles = ['host', 'participant', 'viewer']
        return role in valid_roles

    @staticmethod
    def validate_emotion_data(data: Dict[str, Any]) -> bool:
        """Validate emotion detection data structure"""
        required_fields = ['session_id', 'participant_id', 'timestamp']

        # Check required fields
        for field in required_fields:
            if field not in data:
                return False

        # Validate UUIDs
        if not Validator.validate_uuid(data['session_id']):
            return False

        if not Validator.validate_uuid(data['participant_id']):
            return False

        # Validate timestamp
        if not isinstance(data['timestamp'], (int, float)):
            return False

        # Validate faces array if present
        if 'faces' in data:
            if not isinstance(data['faces'], list):
                return False

            for face in data['faces']:
                if not Validator.validate_face_data(face):
                    return False

        return True

    @staticmethod
    def validate_face_data(face_data: Dict[str, Any]) -> bool:
        """Validate face detection data structure"""
        required_fields = ['bbox', 'confidence', 'emotions']

        # Check required fields
        for field in required_fields:
            if field not in face_data:
                return False

        # Validate bbox
        bbox = face_data['bbox']
        if not isinstance(bbox, list) or len(bbox) != 4:
            return False

        if not all(isinstance(coord, (int, float)) for coord in bbox):
            return False

        # Validate confidence
        confidence = face_data['confidence']
        if not isinstance(confidence, (int, float)) or not (0 <= confidence <= 1):
            return False

        # Validate emotions
        emotions = face_data['emotions']
        if not isinstance(emotions, dict):
            return False

        emotion_labels = ['neutral', 'happy', 'sad', 'angry', 'surprise', 'disgust', 'fear', 'contempt']
        for emotion, value in emotions.items():
            if emotion in emotion_labels:
                if not isinstance(value, (int, float)) or not (0 <= value <= 1):
                    return False

        return True

    @staticmethod
    def validate_image_file(file: FileStorage, max_size: int = 10 * 1024 * 1024) -> bool:
        """Validate uploaded image file"""
        if not file or not file.filename:
            return False

        # Check file size
        file.seek(0, 2)  # Seek to end
        size = file.tell()
        file.seek(0)  # Reset position

        if size > max_size:
            logger.warning(f"File too large: {size} bytes")
            return False

        # Check file type using python-magic
        try:
            file_content = file.read()
            file.seek(0)  # Reset position

            mime_type = magic.from_buffer(file_content, mime=True)
            allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']

            if mime_type not in allowed_types:
                logger.warning(f"Invalid file type: {mime_type}")
                return False

            # Validate image can be opened
            try:
                image = Image.open(io.BytesIO(file_content))
                image.verify()
            except Exception as e:
                logger.warning(f"Invalid image file: {e}")
                return False

            return True

        except Exception as e:
            logger.error(f"File validation error: {e}")
            return False

    @staticmethod
    def validate_frame_data(frame_data: str) -> bool:
        """Validate base64 encoded frame data"""
        if not frame_data or not isinstance(frame_data, str):
            return False

        try:
            # Check if it's valid base64
            import base64
            decoded = base64.b64decode(frame_data)

            # Check reasonable size limits (10MB max)
            if len(decoded) > 10 * 1024 * 1024:
                return False

            return True

        except Exception:
            return False


def validate_request_data(data: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, List[str]]:
    """
    Validate request data against schema

    Args:
        data: Request data to validate
        schema: Validation schema

    Returns:
        Dictionary of field errors
    """
    errors = {}

    for field, rules in schema.items():
        value = data.get(field)
        field_errors = []

        # Required field check
        if rules.get('required', False) and (value is None or value == ''):
            field_errors.append(f"{field} is required")
            continue

        # Skip validation if field is not required and empty
        if not rules.get('required', False) and (value is None or value == ''):
            continue

        # Type validation
        expected_type = rules.get('type')
        if expected_type and not isinstance(value, expected_type):
            field_errors.append(f"{field} must be of type {expected_type.__name__}")
            continue

        # Length validation for strings
        if isinstance(value, str):
            min_length = rules.get('min_length')
            max_length = rules.get('max_length')

            if min_length and len(value) < min_length:
                field_errors.append(f"{field} must be at least {min_length} characters")

            if max_length and len(value) > max_length:
                field_errors.append(f"{field} must be no more than {max_length} characters")

        # Range validation for numbers
        if isinstance(value, (int, float)):
            min_value = rules.get('min_value')
            max_value = rules.get('max_value')

            if min_value is not None and value < min_value:
                field_errors.append(f"{field} must be at least {min_value}")

            if max_value is not None and value > max_value:
                field_errors.append(f"{field} must be no more than {max_value}")

        # Custom validator
        validator_func = rules.get('validator')
        if validator_func and not validator_func(value):
            field_errors.append(f"{field} is invalid")

        # Choices validation
        choices = rules.get('choices')
        if choices and value not in choices:
            field_errors.append(f"{field} must be one of: {', '.join(map(str, choices))}")

        if field_errors:
            errors[field] = field_errors

    return errors


# Common validation schemas
SESSION_CREATE_SCHEMA = {
    'name': {
        'required': True,
        'type': str,
        'min_length': 3,
        'max_length': 100,
        'validator': Validator.validate_session_name
    },
    'host_name': {
        'required': False,
        'type': str,
        'min_length': 1,
        'max_length': 50,
        'validator': Validator.validate_participant_name
    },
    'privacy_mode': {
        'required': False,
        'type': str,
        'choices': ['ephemeral', 'minimal', 'full']
    },
    'consent_required': {
        'required': False,
        'type': bool
    }
}

PARTICIPANT_JOIN_SCHEMA = {
    'name': {
        'required': True,
        'type': str,
        'min_length': 1,
        'max_length': 50,
        'validator': Validator.validate_participant_name
    },
    'secret': {
        'required': True,
        'type': str,
        'validator': Validator.validate_session_secret
    },
    'role': {
        'required': False,
        'type': str,
        'choices': ['participant', 'viewer']
    }
}


def validate_session_create(data: Dict[str, Any]) -> Dict[str, List[str]]:
    """Validate session creation data"""
    return validate_request_data(data, SESSION_CREATE_SCHEMA)


def validate_participant_join(data: Dict[str, Any]) -> Dict[str, List[str]]:
    """Validate participant join data"""
    return validate_request_data(data, PARTICIPANT_JOIN_SCHEMA)