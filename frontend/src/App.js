import React, { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import VideoStream from './components/VideoStream';
import Dashboard from './components/Dashboard';
import ConsentModal from './components/ConsentModal';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import { initializeSocket, disconnectSocket, leaveSession } from './services/websocket';
import { createSession, joinSession } from './services/api';
import './App.css';

function App() {
  const [currentSession, setCurrentSession] = useState(null);
  const [participant, setParticipant] = useState(null);
  const [participants, setParticipants] = useState([]);
  const [showConsent, setShowConsent] = useState(false);
  const [emotionData, setEmotionData] = useState({});
  const [isHost, setIsHost] = useState(false);
  const [socket, setSocket] = useState(null);

  useEffect(() => {
    return () => {
      if (socket) {
        disconnectSocket();
      }
    };
  }, [socket]);

  const handleCreateSession = async (sessionName, hostName) => {
    try {
      const response = await createSession({
        name: sessionName,
        host_name: hostName,
        privacy_mode: 'ephemeral',
        consent_required: true
      });

      setCurrentSession(response.session);
      setParticipant(response.host);
      setIsHost(true);

      // Initialize socket connection
      const socketInstance = initializeSocket({
        onConnect: () => {
          console.log('Connected to server');
        },
        onPrediction: (data) => {
          handleEmotionPrediction(data);
        },
        onParticipantJoined: (data) => {
          setParticipants(prev => [...prev.filter(p => p.id !== data.participant.id), data.participant]);
        },
        onParticipantLeft: (data) => {
          setParticipants(prev => prev.filter(p => p.id !== data.participant_id));
        },
        onSessionState: (data) => {
          setParticipants(data.participants);
        },
        onError: (error) => {
          console.error('Socket error:', error);
        }
      });

      setSocket(socketInstance);

      // Join session room
      socketInstance.emit('join_session', {
        session_id: response.session.id,
        participant_id: response.host.id,
        token: response.access_token
      });

      // Show consent modal for host
      if (response.session.consent_required) {
        setShowConsent(true);
      }

    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const handleJoinSession = async (sessionId, participantName, sessionSecret) => {
    try {
      const response = await joinSession(sessionId, {
        name: participantName,
        secret: sessionSecret
      });

      setCurrentSession(response.session);
      setParticipant(response.participant);
      setIsHost(false);

      // Initialize socket connection
      const socketInstance = initializeSocket({
        onConnect: () => {
          console.log('Connected to server');
        },
        onPrediction: (data) => {
          handleEmotionPrediction(data);
        },
        onParticipantJoined: (data) => {
          setParticipants(prev => [...prev.filter(p => p.id !== data.participant.id), data.participant]);
        },
        onParticipantLeft: (data) => {
          setParticipants(prev => prev.filter(p => p.id !== data.participant_id));
        },
        onSessionState: (data) => {
          setParticipants(data.participants);
        },
        onError: (error) => {
          console.error('Socket error:', error);
        }
      });

      setSocket(socketInstance);

      // Join session room
      socketInstance.emit('join_session', {
        session_id: response.session.id,
        participant_id: response.participant.id,
        token: response.access_token
      });

      // Show consent modal if required
      if (response.session.consent_required) {
        setShowConsent(true);
      }

    } catch (error) {
      console.error('Failed to join session:', error);
    }
  };

  const handleEmotionPrediction = (data) => {
    setEmotionData(prevData => ({
      ...prevData,
      [data.participant_id]: {
        ...data,
        timestamp: Date.now()
      }
    }));
  };

  const handleConsentGiven = (consent) => {
    if (socket && currentSession && participant) {
      socket.emit('give_consent', {
        session_id: currentSession.id,
        participant_id: participant.id,
        consent: consent
      });
    }
    setShowConsent(false);
  };

  const sendFrame = (frameData) => {
    if (socket && currentSession && participant && participant.consent_given !== false) {
      socket.emit('frame', {
        session_id: currentSession.id,
        participant_id: participant.id,
        frame: frameData,
        timestamp: Date.now() / 1000
      });
    }
  };

  const handleLeaveSession = () => {
    if (socket && currentSession && participant) {
      socket.emit('leave_session', {
        session_id: currentSession.id,
        participant_id: participant.id
      });
      disconnectSocket();
    }
    setCurrentSession(null);
    setParticipant(null);
    setParticipants([]);
    setEmotionData({});
    setIsHost(false);
    setSocket(null);
  };

  if (!currentSession) {
    return <SessionSetup
      onCreateSession={handleCreateSession}
      onJoinSession={handleJoinSession}
    />;
  }

  return (
    <div className="app">
      {showConsent && (
        <ConsentModal
          onConsentGiven={handleConsentGiven}
          sessionName={currentSession.name}
        />
      )}

      <Navbar
        session={currentSession}
        participant={participant}
        onLeaveSession={handleLeaveSession}
        isHost={isHost}
      />

      <div className="main-interface">
        <div className="video-section">
          <VideoStream
            participant={participant}
            participants={participants}
            emotionData={emotionData}
            onFrameCapture={sendFrame}
            socket={socket}
          />
        </div>

        <div className="dashboard-section">
          <Dashboard
            session={currentSession}
            participants={participants}
            emotionData={emotionData}
            isHost={isHost}
          />
        </div>
      </div>

      <Footer
        session={currentSession}
        participants={participants}
        emotionData={emotionData}
      />
    </div>
  );
}

function SessionSetup({ onCreateSession, onJoinSession }) {
  const [mode, setMode] = useState('create'); // 'create' or 'join'
  const [sessionName, setSessionName] = useState('');
  const [hostName, setHostName] = useState('');
  const [participantName, setParticipantName] = useState('');
  const [sessionId, setSessionId] = useState('');
  const [sessionSecret, setSessionSecret] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();

    if (mode === 'create') {
      onCreateSession(sessionName, hostName);
    } else {
      onJoinSession(sessionId, participantName, sessionSecret);
    }
  };

  return (
    <div className="session-setup">
      <div className="setup-container">
        <div className="setup-header">
          <div className="logo">
            <span className="logo-icon">🎭</span>
            <h1>EmotionAI</h1>
          </div>
          <p className="tagline">Real-time Emotion Detection powered by AI</p>
        </div>

        <div className="mode-selector">
          <button
            className={mode === 'create' ? 'active' : ''}
            onClick={() => setMode('create')}
          >
            <span className="btn-icon">➕</span>
            Create Session
          </button>
          <button
            className={mode === 'join' ? 'active' : ''}
            onClick={() => setMode('join')}
          >
            <span className="btn-icon">🔗</span>
            Join Session
          </button>
        </div>

        <form onSubmit={handleSubmit} className="setup-form">
          {mode === 'create' ? (
            <>
              <div className="form-group">
                <label>Session Name</label>
                <div className="input-wrapper">
                  <span className="input-icon">📋</span>
                  <input
                    type="text"
                    value={sessionName}
                    onChange={(e) => setSessionName(e.target.value)}
                    required
                    placeholder="Enter session name"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Your Name</label>
                <div className="input-wrapper">
                  <span className="input-icon">👤</span>
                  <input
                    type="text"
                    value={hostName}
                    onChange={(e) => setHostName(e.target.value)}
                    required
                    placeholder="Enter your name"
                  />
                </div>
              </div>
            </>
          ) : (
            <>
              <div className="form-group">
                <label>Session ID</label>
                <div className="input-wrapper">
                  <span className="input-icon">🔑</span>
                  <input
                    type="text"
                    value={sessionId}
                    onChange={(e) => setSessionId(e.target.value)}
                    required
                    placeholder="Enter session ID"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Session Secret</label>
                <div className="input-wrapper">
                  <span className="input-icon">🔐</span>
                  <input
                    type="text"
                    value={sessionSecret}
                    onChange={(e) => setSessionSecret(e.target.value)}
                    required
                    placeholder="Enter session secret"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Your Name</label>
                <div className="input-wrapper">
                  <span className="input-icon">👤</span>
                  <input
                    type="text"
                    value={participantName}
                    onChange={(e) => setParticipantName(e.target.value)}
                    required
                    placeholder="Enter your name"
                  />
                </div>
              </div>
            </>
          )}

          <button type="submit" className="submit-btn">
            {mode === 'create' ? '🚀 Create New Session' : '🎯 Join Session'}
          </button>
        </form>

        <div className="privacy-notice">
          <div className="privacy-header">
            <span className="privacy-icon">🔒</span>
            <span>Privacy & Security</span>
          </div>
          <p>This application uses advanced AI to detect emotions in real-time. All processing is done securely with end-to-end encryption, and you have full control over your privacy settings.</p>
          <ul className="privacy-features">
            <li>✅ Real-time facial expression analysis</li>
            <li>✅ No audio recording or speech analysis</li>
            <li>✅ You can disable detection anytime</li>
            <li>✅ Data automatically deleted after session</li>
          </ul>
        </div>

        <div className="setup-footer">
          <p>Powered by Deep Learning • Built with ❤️</p>
        </div>
      </div>
    </div>
  );
}

export default App;
