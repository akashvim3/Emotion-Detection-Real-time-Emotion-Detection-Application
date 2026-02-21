import React, { useRef, useEffect, useState, useCallback } from 'react';
import EmotionOverlay from './EmotionOverlay';
import { useWebRTC } from '../hooks/useWebRTC';

const VideoStream = ({ participant, participants, emotionData, onFrameCapture, socket }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [stream, setStream] = useState(null);
  const [isCapturing, setIsCapturing] = useState(false);
  const [captureInterval, setCaptureInterval] = useState(null);
  const [remoteStreams, setRemoteStreams] = useState({});

  // WebRTC hook for peer-to-peer connections
  const { peers, createOffer, handleOffer, handleAnswer, handleIceCandidate } = useWebRTC(socket);

  useEffect(() => {
    startCamera();
    return () => {
      stopCamera();
    };
  }, []);

  useEffect(() => {
    if (socket) {
      socket.on('webrtc_signal', handleWebRTCSignal);
      return () => {
        socket.off('webrtc_signal');
      };
    }
  }, [socket]);

  const startCamera = async () => {
    try {
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          frameRate: { ideal: 30 }
        },
        audio: true
      });

      setStream(mediaStream);

      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
      }

      // Start frame capture for emotion detection
      startFrameCapture();

    } catch (error) {
      console.error('Error accessing camera:', error);
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop());
      setStream(null);
    }

    if (captureInterval) {
      clearInterval(captureInterval);
      setCaptureInterval(null);
    }

    setIsCapturing(false);
  };

  const startFrameCapture = () => {
    if (isCapturing) return;

    setIsCapturing(true);

    const interval = setInterval(() => {
      captureFrame();
    }, 500); // Capture every 500ms for emotion detection

    setCaptureInterval(interval);
  };

  const captureFrame = useCallback(() => {
    if (!videoRef.current || !canvasRef.current || !onFrameCapture) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    // Set canvas size to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    // Draw current frame to canvas
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    // Convert to base64 JPEG
    canvas.toBlob((blob) => {
      if (blob) {
        const reader = new FileReader();
        reader.onloadend = () => {
          const base64data = reader.result.split(',')[1];
          onFrameCapture(base64data);
        };
        reader.readAsDataURL(blob);
      }
    }, 'image/jpeg', 0.8);
  }, [onFrameCapture]);

  const handleWebRTCSignal = (data) => {
    const { from, signal } = data;

    if (signal.type === 'offer') {
      handleOffer(from, signal);
    } else if (signal.type === 'answer') {
      handleAnswer(from, signal);
    } else if (signal.candidate) {
      handleIceCandidate(from, signal);
    }
  };

  const getParticipantEmotion = (participantId) => {
    const data = emotionData[participantId];
    if (!data || !data.faces || data.faces.length === 0) {
      return null;
    }

    // Get the most recent face data
    const faceData = data.faces[0];
    return {
      dominant: faceData.dominant_emotion,
      confidence: faceData.dominant_confidence,
      emotions: faceData.emotions,
      bbox: faceData.bbox
    };
  };

  return (
    <div className="video-stream-container">
      {/* Local Video */}
      <div className="local-video-wrapper">
        <div className="video-container">
          <video
            ref={videoRef}
            autoPlay
            muted
            playsInline
            className="video-element"
          />

          {/* Emotion overlay for local video */}
          {participant && (
            <EmotionOverlay
              emotion={getParticipantEmotion(participant.id)}
              participant={participant}
            />
          )}

          <div className="video-controls">
            <button
              onClick={() => setIsCapturing(!isCapturing)}
              className={`control-btn ${isCapturing ? 'active' : ''}`}
            >
              {isCapturing ? 'Stop Detection' : 'Start Detection'}
            </button>
          </div>
        </div>

        <div className="participant-info">
          <span className="participant-name">{participant?.name} (You)</span>
          <span className="participant-status">
            {isCapturing ? '🔴 Detecting' : '⚫ Paused'}
          </span>
        </div>
      </div>

      {/* Remote Videos */}
      <div className="remote-videos">
        {participants.filter(p => p.id !== participant?.id).map(remoteParticipant => (
          <RemoteVideoCard
            key={remoteParticipant.id}
            participant={remoteParticipant}
            emotion={getParticipantEmotion(remoteParticipant.id)}
            stream={remoteStreams[remoteParticipant.id]}
          />
        ))}
      </div>

      {/* Hidden canvas for frame capture */}
      <canvas
        ref={canvasRef}
        style={{ display: 'none' }}
      />
    </div>
  );
};

const RemoteVideoCard = ({ participant, emotion, stream }) => {
  const videoRef = useRef(null);

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
    }
  }, [stream]);

  return (
    <div className="remote-video-card">
      <div className="video-container">
        {stream ? (
          <video
            ref={videoRef}
            autoPlay
            playsInline
            className="video-element"
          />
        ) : (
          <div className="no-video-placeholder">
            <div className="avatar">
              {participant.name.charAt(0).toUpperCase()}
            </div>
          </div>
        )}

        <EmotionOverlay
          emotion={emotion}
          participant={participant}
        />
      </div>

      <div className="participant-info">
        <span className="participant-name">{participant.name}</span>
        <span className="participant-role">{participant.role}</span>
      </div>
    </div>
  );
};

export default VideoStream;
