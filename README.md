# Emotion Detection - Real-time Emotion Detection Application

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.0.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/React-18.2.0-blue" alt="React">
  <img src="https://img.shields.io/badge/Flask-2.3.3-black" alt="Flask">
  <img src="https://img.shields.io/badge/PyTorch-2.0.1-red" alt="PyTorch">
</p>

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Backend API Documentation](#backend-api-documentation)
- [Frontend Components](#frontend-components)
- [Configuration](#configuration)
- [Privacy & Security](#privacy--security)
- [Deployment](#deployment)
- [Development](#development)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

EmotionAI is a real-time emotion detection application that uses advanced deep learning to analyze facial expressions in video calls. The application provides instant feedback on emotional states including happiness, sadness, anger, surprise, disgust, fear, contempt, and neutral expressions, along with engagement metrics.

### Use Cases

- **Remote Learning**: Monitor student engagement during online classes
- **Customer Service**: Analyze customer reactions during video calls
- **Market Research**: Gather real-time feedback on presentations
- **Telehealth**: Support emotional assessment in remote therapy sessions
- **Team Collaboration**: Understand team dynamics in virtual meetings

---

## Features

### Core Features

- 🎭 **Real-time Emotion Detection**: Detect 8 basic emotions + engagement & confusion
- 📹 **Video Streaming**: WebRTC-powered peer-to-peer video communication
- 📊 **Live Analytics**: Real-time dashboards with emotion trends
- 👥 **Multi-participant Support**: Support multiple participants in a session
- 🔒 **Privacy First**: Multiple privacy modes (ephemeral, minimal, full)
- ✅ **Consent Management**: Built-in consent flow for ethical emotion tracking
- 📈 **Analytics Dashboard**: Historical data and participant comparison
- 🎨 **Professional UI**: Modern, responsive interface with dark/light themes

### Technical Features

- **Face Detection**: MTCNN, Dlib, or OpenCV Haar Cascade
- **Emotion Recognition**: Lightweight CNN with temporal smoothing
- **WebRTC**: Peer-to-peer video streaming with low latency
- **WebSocket**: Real-time bidirectional communication
- **RESTful API**: Full CRUD operations for sessions and participants

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        EmotionAI Architecture                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐  │
│  │   Frontend   │◄────│    Backend   │◄────│   Database   │  │
│  │    (React)   │     │   (Flask)    │     │  (SQLAlchemy)│  │
│  └──────────────┘     └──────────────┘     └──────────────┘  │
│         │                     │                     │          │
│         ▼                     ▼                     ▼          │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐  │
│  │  WebSocket   │────►│   Emotion    │────►│    Redis     │  │
│  │   Client     │     │   Detector   │     │   (Cache)    │  │
│  └──────────────┘     └──────────────┘     └──────────────┘  │
│         │                     │                               │
│         ▼                     ▼                               │
│  ┌──────────────┐     ┌──────────────┐                       │
│  │    WebRTC    │     │    PyTorch   │                       │
│  │   Video      │     │    Model     │                       │
│  └──────────────┘     └──────────────┘                       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Component Description

| Component | Description |
|-----------|-------------|
| **Frontend** | React-based SPA with WebRTC video streaming |
| **Backend** | Flask REST API with SocketIO for real-time communication |
| **Database** | SQLAlchemy ORM (PostgreSQL/SQLite) |
| **Cache** | Redis for session management and pub/sub |
| **ML Engine** | PyTorch-based emotion detection with temporal smoothing |

---

## Tech Stack

### Frontend

- **React 18** - UI framework
- **React Router** - Navigation
- **Socket.IO Client** - Real-time communication
- **WebRTC** - Video streaming
- **Recharts/D3** - Data visualization

### Backend

- **Flask 2.3** - Web framework
- **Flask-SocketIO** - WebSocket support
- **Flask-JWT-Extended** - Authentication
- **SQLAlchemy 2.0** - ORM
- **PyTorch 2.0** - Machine learning
- **MTCNN** - Face detection
- **OpenCV** - Image processing
- **Redis** - Caching and pub/sub

---

## Installation

### Prerequisites

- Node.js 18+ and npm
- Python 3.9+
- PostgreSQL (optional, SQLite for development)
- Redis (optional)

### Clone the Repository

```bash
git clone https://github.com/yourusername/emotion-ai.git
cd emotion-ai
```

### Backend Setup

1. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run the backend**:
   ```bash
   python run.py
   ```

The backend will start on `http://localhost:5000`

### Frontend Setup

1. **Install dependencies**:
   ```bash
   cd frontend
   npm install
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env if needed
   ```

3. **Run the frontend**:
   ```bash
   npm start
   ```

The frontend will start on `http://localhost:3000`

---

## Quick Start

### 1. Start the Backend

```bash
cd backend
python run.py
```

### 2. Start the Frontend

```bash
cd frontend
npm start
```

### 3. Use the Application

1. Open `http://localhost:3000` in your browser
2. Create a new session or join an existing one
3. Grant camera/microphone permissions
4. Provide consent for emotion detection
5. Start your video call with emotion tracking!

---

## Backend API Documentation

### Sessions API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/sessions` | Create a new session |
| GET | `/api/sessions/<id>` | Get session details |
| PUT | `/api/sessions/<id>` | Update session |
| DELETE | `/api/sessions/<id>` | Delete session |
| POST | `/api/sessions/<id>/participants` | Join session |
| GET | `/api/sessions/<id>/analytics` | Get session analytics |

### Participants API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/participants/<id>` | Get participant details |
| PUT | `/api/participants/<id>` | Update participant |
| DELETE | `/api/participants/<id>` | Remove participant |
| PUT | `/api/participants/<id>/consent` | Update consent status |
| GET | `/api/participants/session/<session_id>` | Get session participants |
| GET | `/api/participants/<id>/emotion-history` | Get emotion history |

### Models API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/models/info` | Get model information |
| GET | `/api/models/statistics` | Get model statistics |
| POST | `/api/models/load` | Load/reload model |
| GET | `/api/models/config` | Get model configuration |
| PUT | `/api/models/config` | Update model configuration |
| GET | `/api/models/health` | Health check |

### WebSocket Events

| Event | Direction | Description |
|-------|-----------|-------------|
| `connect` | Server→Client | Connection established |
| `join_session` | Client→Server | Join a session room |
| `leave_session` | Client→Server | Leave session |
| `frame` | Client→Server | Send video frame |
| `prediction` | Server→Client | Emotion prediction result |
| `participant_joined` | Server→Client | New participant joined |
| `participant_left` | Server→Client | Participant left |
| `give_consent` | Client→Server | Update consent |
| `consent_updated` | Server→Client | Consent updated |
| `webrtc_signal` | Bidirectional | WebRTC signaling |

---

## Frontend Components

### Core Components

| Component | Description |
|-----------|-------------|
| `App.js` | Main application component with routing |
| `VideoStream.js` | Video capture and WebRTC streaming |
| `Dashboard.js` | Real-time analytics dashboard |
| `EmotionOverlay.js` | Emotion visualization overlay |
| `ParticipantTimeline.js` | Emotion timeline chart |
| `ConsentModal.js` | Privacy consent modal |
| `Navbar.js` | Navigation bar |
| `Footer.js` | Footer with stats and help |

### Services

| Service | Description |
|---------|-------------|
| `api.js` | REST API client |
| `websocket.js` | WebSocket client |
| `webrtc.js` | WebRTC utilities |

### Hooks

| Hook | Description |
|------|-------------|
| `useWebRTC.js` | WebRTC peer connection management |

---

## Configuration

### Environment Variables

#### Backend (.env)

```env
# Flask Configuration
SECRET_KEY=your-secret-key
FLASK_DEBUG=True
PORT=5000

# Database
DATABASE_URL=sqlite:///emotion_detection.db
# Or for PostgreSQL:
# DATABASE_URL=postgresql://user:password@localhost/emotionai

# JWT
JWT_SECRET_KEY=your-jwt-secret

# Redis
REDIS_URL=redis://localhost:6379

# CORS
CORS_ORIGINS=http://localhost:3000
```

#### Frontend (.env)

```env
REACT_APP_API_URL=http://localhost:5000/api
REACT_APP_SOCKET_URL=http://localhost:5000
```

### Privacy Modes

| Mode | Description |
|------|-------------|
| `ephemeral` | No emotion data stored permanently |
| `minimal` | Only aggregated emotions stored |
| `full` | All data stored for analytics |

---

## Privacy & Security

### Data Handling

- 🔒 **End-to-end encryption** for all communications
- 🗑️ **Automatic data deletion** after session ends (ephemeral mode)
- ✅ **Consent-first approach** - users must opt-in
- 🎭 **No audio recording** - only visual expressions analyzed
- 🔐 **Secure authentication** with JWT tokens

### Privacy Features

1. **Consent Management**: Built-in consent flow
2. **Data Minimization**: Only essential data collected
3. **User Control**: Participants can disable detection anytime
4. **Transparency**: Clear privacy policy and data usage

### Security Best Practices

- JWT-based authentication
- CORS protection
- Input validation
- SQL injection prevention
- Secure WebSocket connections

---

## Deployment

### Docker Deployment

#### Backend

```bash
cd backend
docker build -t emotionai-backend .
docker run -p 5000:5000 emotionai-backend
```

#### Frontend

```bash
cd frontend
docker build -t emotionai-frontend .
docker run -p 3000:3000 emotionai-frontend
```

#### Docker Compose

```bash
docker-compose up --build
```

### Production Deployment

1. **Set production environment variables**
2. **Use PostgreSQL for database**
3. **Configure Redis for caching**
4. **Set up reverse proxy (Nginx)**
5. **Enable SSL/HTTPS**
6. **Configure logging and monitoring**

See `backend/deployment.yaml` for Kubernetes deployment configuration.

---

## Development

### Running in Development Mode

```bash
# Backend
cd backend
python run.py

# Frontend (in another terminal)
cd frontend
npm start
```

### Code Style

- **Python**: Black formatter, Flake8 linter
- **JavaScript**: ESLint, Prettier

```bash
# Python formatting
black .

# JavaScript formatting
npm run format
```

### Adding New Features

1. Create a new branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Add tests
4. Commit: `git commit -m "Add your feature"`
5. Push: `git push origin feature/your-feature`
6. Create Pull Request

---

## Testing

### Backend Tests

```bash
cd backend
pytest tests/ -v
```

### Frontend Tests

```bash
cd frontend
npm test
```

### Coverage

```bash
cd backend
pytest --cov=app tests/
```

---

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

### Contributors

- Main Developer - [Akash Vimal](https://github.com/akashvim3)

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.


---

## Acknowledgments

- [MTCNN](https://github.com/ipazc/mtcnn) - Face detection
- [PyTorch](https://pytorch.org/) - Deep learning framework
- [Flask-SocketIO](https://flask-socketio.readthedocs.io/) - WebSocket support
- [WebRTC](https://webrtc.org/) - Real-time communication

---

## Support

- 📧 Email: support@emotionai.example.com
- 💬 Discord: [Join our community](https://discord.gg/emotionai)
- 📖 Documentation: [Wiki](https://github.com/yourusername/emotion-ai/wiki)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/emotion-ai/issues)

---

<p align="center">
  Made with ❤️ by Emotion Detection Team
</p>
