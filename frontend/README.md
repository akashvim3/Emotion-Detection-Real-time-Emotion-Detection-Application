# Live Emotion Detection in Video Calls

A production-ready web application for real-time emotion detection in video calls using deep learning. The system detects and analyzes facial emotions across multiple participants, providing live visualizations and comprehensive analytics.

## 🌟 Features

- **Real-time Emotion Detection**: Detect 8 different emotions (neutral, happy, sad, angry, surprise, disgust, fear, contempt) in real-time
- **Multi-participant Support**: Simultaneous emotion tracking for multiple video call participants
- **Live Dashboard**: Interactive dashboard with real-time emotion overlays and timeline analytics
- **Privacy-first Design**: Configurable privacy modes with consent management
- **WebRTC Integration**: Direct peer-to-peer video streaming with emotion analysis
- **Temporal Smoothing**: Advanced algorithms to reduce emotion prediction jitter
- **Scalable Architecture**: Horizontally scalable inference workers with Docker support
- **Production Ready**: Complete with authentication, rate limiting, monitoring, and deployment scripts

## 🏗️ Architecture

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.9+ (for local development)
- Node.js 16+ (for frontend development)
- GPU with CUDA support (optional, for better performance)

### Using Docker (Recommended)

1. **Clone the repository**
git clone https://github.com/your-repo/emotion-detection-app.git
cd emotion-detection-app

2. **Set up environment variables**
cp .env.example .env
Edit .env file with your configuration

3. **Start the application**
Development environment
docker-compose up -d
Production environment
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

4. **Access the application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- API Documentation: http://localhost:5000/docs

### Local Development Setup

1. **Backend Setup**
cd backend
python -m venv venv
source venv/bin/activate # On Windows: venv\Scripts\activate
pip install -r requirements.txt
Set up database
flask db upgrade
Run backend
python run.py

2. **Frontend Setup**
cd frontend
npm install
npm start
## 📖 Usage Guide

### Creating a Session

1. Open the application in your browser
2. Click "Create Session"
3. Enter session name and your name
4. Share the generated Session ID and Secret with participants

### Joining a Session

1. Click "Join Session"
2. Enter the Session ID and Secret provided by the host
3. Enter your name
4. Grant camera permissions when prompted

### Privacy & Consent

- **Consent Required**: Users must explicitly consent to emotion detection
- **Privacy Modes**:
- `ephemeral`: No data stored, real-time processing only
- `minimal`: Basic analytics stored, no raw video
- `full`: Complete analytics and encrypted features stored
- **Opt-out**: Users can disable emotion detection at any time

### Understanding Emotion Data

The system detects:
- **Basic Emotions**: neutral, happy, sad, angry, surprise, disgust, fear, contempt
- **Meta-states**: engagement level, confusion indicators
- **Confidence Scores**: Reliability of each prediction
- **Temporal Trends**: Smoothed emotion trajectories over time

## 🔧 Configuration

### Environment Variables

Key configuration options in `.env`:

Database
DATABASE_URL=postgresql://user:pass@localhost/emotion_detection
Security
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-key
Models
EMOTION_MODEL_PATH=./models/pretrained/emotion_model_best.pth
FACE_DETECTOR_TYPE=mtcnn
INFERENCE_WORKERS=2
Privacy
DEFAULT_PRIVACY_MODE=ephemeral
CONSENT_REQUIRED=true

### Model Configuration

The system supports multiple face detectors:
- **MTCNN**: High accuracy, slower processing
- **RetinaFace**: Balanced accuracy and speed
- **OpenCV**: Fast, lower accuracy

Emotion models can be swapped by changing the `EMOTION_MODEL_PATH` variable.

## 🧠 AI Models

### Face Detection
- **Primary**: MTCNN for robust face detection and landmark extraction
- **Alternative**: RetinaFace for production speed/accuracy balance
- **Fallback**: OpenCV Haar cascades for CPU-only environments

### Emotion Recognition
- **Architecture**: Custom CNN with temporal smoothing
- **Training Data**: AffectNet, FER2013, RAF-DB datasets
- **Accuracy**: ~85% on validation data
- **Inference Speed**: <300ms on GPU, <1s on CPU

### Temporal Modeling
- **Smoothing**: Exponential moving average with configurable alpha
- **Tracking**: IoU-based face tracking across frames
- **Consistency**: Variance-based confidence scoring

## 🔒 Security & Privacy

### Data Protection
- **Encryption**: AES-256 encryption for sensitive data
- **Transport Security**: TLS 1.3 for all communications
- **Access Control**: JWT-based authentication with role-based permissions

### Privacy Compliance
- **GDPR Ready**: Data minimization, consent management, right to deletion
- **Configurable Retention**: Automatic data cleanup after configurable periods
- **Audit Logging**: Complete audit trail of data processing activities

### Security Headers
- Content Security Policy (CSP)
- HTTP Strict Transport Security (HSTS)
- X-Frame-Options, X-XSS-Protection
- Rate limiting and DDoS protection

## 📊 Monitoring & Analytics

### Performance Monitoring
- **Metrics**: Response times, throughput, error rates
- **Health Checks**: Automated service health monitoring
- **Alerting**: Configurable alerts for system issues

### Business Analytics
- **Session Analytics**: Participation rates, duration, engagement
- **Emotion Insights**: Aggregate emotion patterns and trends
- **Usage Statistics**: Feature usage and adoption metrics

## 🚀 Deployment

### Docker Deployment
Database
DATABASE_URL=postgresql://user:pass@localhost/emotion_detection
Security
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-key
Models
EMOTION_MODEL_PATH=./models/pretrained/emotion_model_best.pth
FACE_DETECTOR_TYPE=mtcnn
INFERENCE_WORKERS=2
Privacy
DEFAULT_PRIVACY_MODE=ephemeral
CONSENT_REQUIRED=true

### Model Configuration

The system supports multiple face detectors:
- **MTCNN**: High accuracy, slower processing
- **RetinaFace**: Balanced accuracy and speed
- **OpenCV**: Fast, lower accuracy

Emotion models can be swapped by changing the `EMOTION_MODEL_PATH` variable.

## 🧠 AI Models

### Face Detection
- **Primary**: MTCNN for robust face detection and landmark extraction
- **Alternative**: RetinaFace for production speed/accuracy balance
- **Fallback**: OpenCV Haar cascades for CPU-only environments

### Emotion Recognition
- **Architecture**: Custom CNN with temporal smoothing
- **Training Data**: AffectNet, FER2013, RAF-DB datasets
- **Accuracy**: ~85% on validation data
- **Inference Speed**: <300ms on GPU, <1s on CPU

### Temporal Modeling
- **Smoothing**: Exponential moving average with configurable alpha
- **Tracking**: IoU-based face tracking across frames
- **Consistency**: Variance-based confidence scoring

## 🔒 Security & Privacy

### Data Protection
- **Encryption**: AES-256 encryption for sensitive data
- **Transport Security**: TLS 1.3 for all communications
- **Access Control**: JWT-based authentication with role-based permissions

### Privacy Compliance
- **GDPR Ready**: Data minimization, consent management, right to deletion
- **Configurable Retention**: Automatic data cleanup after configurable periods
- **Audit Logging**: Complete audit trail of data processing activities

### Security Headers
- Content Security Policy (CSP)
- HTTP Strict Transport Security (HSTS)
- X-Frame-Options, X-XSS-Protection
- Rate limiting and DDoS protection

## 📊 Monitoring & Analytics

### Performance Monitoring
- **Metrics**: Response times, throughput, error rates
- **Health Checks**: Automated service health monitoring
- **Alerting**: Configurable alerts for system issues

### Business Analytics
- **Session Analytics**: Participation rates, duration, engagement
- **Emotion Insights**: Aggregate emotion patterns and trends
- **Usage Statistics**: Feature usage and adoption metrics

## 🚀 Deployment

### Docker Deployment
Production deployment
./deploy.sh production
Staging deployment
./deploy.sh staging

### Kubernetes Deployment
Apply Kubernetes manifests
kubectl apply -f k8s/
Check deployment status
kubectl get pods -l app=emotion-detection

### Cloud Deployment
- **AWS**: ECS with Fargate or EKS
- **Google Cloud**: GKE or Cloud Run
- **Azure**: AKS or Container Instances

## 🧪 Testing

### Running Tests
Backend tests
cd backend
python -m pytest tests/ -v --cov
Frontend tests
cd frontend
npm test -- --coverage
Integration tests
python -m pytest tests/integration/ -v
Performance benchmarks
python benchmark.py --model-path ./models/emotion_model.pth

### Test Coverage
- Unit tests: >90% code coverage
- Integration tests: End-to-end workflows
- Performance tests: Latency and throughput benchmarks
- Security tests: Authentication and authorization

## 🔧 Development

### Project Structure
emotion-detection-app/
├── backend/ # Flask backend
│ ├── app/ # Application modules
│ ├── models/ # AI models
│ ├── tests/ # Test suite
│ └── requirements.txt # Python dependencies
├── frontend/ # React frontend
│ ├── src/ # Source code
│ ├── public/ # Static assets
│ └── package.json # Node dependencies
├── docker-compose.yml # Docker services
├── k8s/ # Kubernetes manifests
└── docs/ # Documentation

### Contributing
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/new-feature`
3. Make changes and add tests
4. Run the test suite: `npm test` and `pytest`
5. Submit a pull request

### Code Style
- **Backend**: Black formatter, flake8 linting
- **Frontend**: Prettier formatter, ESLint
- **Documentation**: Markdown with consistent formatting

## 📚 API Documentation

### REST Endpoints
- `POST /api/sessions` - Create new session
- `GET /api/sessions/{id}` - Get session details
- `POST /api/sessions/{id}/participants` - Join session
- `GET /api/sessions/{id}/analytics` - Get analytics

### WebSocket Events
- `join_session` - Join a session room
- `frame` - Send video frame for processing
- `prediction` - Receive emotion predictions
- `participant_joined/left` - Participant status updates

Full API documentation available at `/api/docs` when running.

## ⚡ Performance

### Benchmarks
- **Face Detection**: 50ms average (MTCNN), 20ms (OpenCV)
- **Emotion Inference**: 45ms average per face
- **End-to-end**: <300ms total pipeline latency
- **Throughput**: 20+ FPS on modern GPUs, 5+ FPS on CPU

### Optimization Tips
- Use GPU acceleration when available
- Batch process multiple faces together
- Adjust model resolution for speed/accuracy tradeoff
- Enable temporal smoothing to reduce computational load

## 🐛 Troubleshooting

### Common Issues

**Camera Access Denied**
- Check browser permissions
- Ensure HTTPS in production
- Verify WebRTC compatibility

**Poor Detection Accuracy**
- Ensure adequate lighting
- Check camera resolution
- Verify model file integrity

**High Latency**
- Monitor system resources
- Check network connectivity
- Consider reducing frame rate

### Debug Mode
Enable debug logging
export LOG_LEVEL=DEBUG
export FLASK_ENV=development
View real-time logs
docker-compose logs -f backend

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Support

- **Documentation**: [docs/](docs/)
- **Issues**: GitHub Issues
- **Email**: support@yourcompany.com
- **Discord**: Join our community server

## 🙏 Acknowledgments

- OpenCV community for computer vision tools
- PyTorch team for deep learning framework
- React community for frontend framework
- Contributors to open emotion datasets (AffectNet, FER2013)

---

**Built with ❤️ for better human-computer interaction**