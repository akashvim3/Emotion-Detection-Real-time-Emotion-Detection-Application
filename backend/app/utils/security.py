import secrets
import hashlib
import bcrypt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SecurityManager:
    """Security utilities for encryption, hashing, and key management"""

    def __init__(self, master_key: Optional[str] = None):
        self.master_key = master_key or os.getenv('MASTER_KEY', self._generate_master_key())
        self._cipher_suite = None

    def _generate_master_key(self) -> str:
        """Generate a new master key"""
        key = Fernet.generate_key()
        return key.decode()

    def _get_cipher_suite(self) -> Fernet:
        """Get or create cipher suite"""
        if self._cipher_suite is None:
            key = self.master_key.encode() if isinstance(self.master_key, str) else self.master_key
            self._cipher_suite = Fernet(key)
        return self._cipher_suite

    def encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        try:
            cipher_suite = self._get_cipher_suite()
            encrypted_data = cipher_suite.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted_data).decode()
        except Exception as e:
            logger.error(f"Encryption error: {e}")
            raise

    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        try:
            cipher_suite = self._get_cipher_suite()
            decoded_data = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = cipher_suite.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise

    def derive_key_from_password(self, password: str, salt: bytes = None) -> tuple[bytes, bytes]:
        """Derive encryption key from password"""
        if salt is None:
            salt = os.urandom(16)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = kdf.derive(password.encode())
        return key, salt


def generate_session_secret() -> str:
    """Generate a secure session secret"""
    return secrets.token_urlsafe(32)


def hash_secret(secret: str) -> str:
    """Hash a secret using bcrypt"""
    return bcrypt.hashpw(secret.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_secret(secret: str, hashed: str) -> bool:
    """Verify a secret against its hash"""
    try:
        return bcrypt.checkpw(secret.encode('utf-8'), hashed.encode('utf-8'))
    except Exception as e:
        logger.error(f"Secret verification error: {e}")
        return False


def generate_secure_token(length: int = 32) -> str:
    """Generate a secure random token"""
    return secrets.token_urlsafe(length)


def hash_file_content(file_path: str) -> str:
    """Generate SHA-256 hash of file content"""
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    except Exception as e:
        logger.error(f"File hashing error: {e}")
        return ""


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage"""
    import re
    # Remove or replace unsafe characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255 - len(ext)] + ext
    return filename


def validate_session_id(session_id: str) -> bool:
    """Validate session ID format"""
    import re
    # UUID format validation
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, session_id, re.IGNORECASE))


def create_csrf_token() -> str:
    """Generate CSRF token"""
    return secrets.token_urlsafe(32)


def verify_csrf_token(token: str, expected: str) -> bool:
    """Verify CSRF token using constant-time comparison"""
    return secrets.compare_digest(token, expected)


class RateLimiter:
    """Simple rate limiter for API endpoints"""

    def __init__(self):
        self.clients = {}
        self.cleanup_interval = 3600  # 1 hour
        self.last_cleanup = 0

    def is_allowed(self, client_id: str, max_requests: int = 100, window: int = 3600) -> bool:
        """Check if client is within rate limits"""
        import time

        current_time = time.time()

        # Periodic cleanup
        if current_time - self.last_cleanup > self.cleanup_interval:
            self._cleanup_old_entries(current_time - window)
            self.last_cleanup = current_time

        # Check client rate limit
        if client_id not in self.clients:
            self.clients[client_id] = []

        client_requests = self.clients[client_id]

        # Remove old requests outside window
        client_requests[:] = [req_time for req_time in client_requests if current_time - req_time < window]

        # Check if under limit
        if len(client_requests) < max_requests:
            client_requests.append(current_time)
            return True

        return False

    def _cleanup_old_entries(self, cutoff_time: float):
        """Remove old client entries"""
        clients_to_remove = []
        for client_id, requests in self.clients.items():
            requests[:] = [req_time for req_time in requests if req_time > cutoff_time]
            if not requests:
                clients_to_remove.append(client_id)

        for client_id in clients_to_remove:
            del self.clients[client_id]


# Global rate limiter instance
rate_limiter = RateLimiter()


def apply_rate_limit(client_id: str, max_requests: int = 100) -> bool:
    """Apply rate limiting to a client"""
    return rate_limiter.is_allowed(client_id, max_requests)


def secure_headers():
    """Return security headers for Flask responses"""
    return {
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block',
        'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
        'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline';",
        'Referrer-Policy': 'strict-origin-when-cross-origin'
    }
