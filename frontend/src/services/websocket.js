import io from 'socket.io-client';

let socket = null;

export const initializeSocket = (options = {}) => {
  const {
    onConnect,
    onDisconnect,
    onPrediction,
    onParticipantJoined,
    onParticipantLeft,
    onSessionState,
    onError,
    onStatistics,
    onConsentUpdated
  } = options;

  if (socket) {
    socket.disconnect();
  }

  socket = io(process.env.REACT_APP_SOCKET_URL || 'http://localhost:5000', {
    transports: ['websocket', 'polling'],
    timeout: 20000,
    reconnection: true,
    reconnectionDelay: 1000,
    reconnectionDelayMax: 5000,
    reconnectionAttempts: 5
  });

  // Connection events
  socket.on('connect', () => {
    console.log('Socket connected:', socket.id);
    if (onConnect) onConnect();
  });

  socket.on('disconnect', (reason) => {
    console.log('Socket disconnected:', reason);
    if (onDisconnect) onDisconnect(reason);
  });

  socket.on('connect_error', (error) => {
    console.error('Socket connection error:', error);
    if (onError) onError(error);
  });

  // Custom events
  socket.on('prediction', (data) => {
    if (onPrediction) onPrediction(data);
  });

  socket.on('participant_joined', (data) => {
    if (onParticipantJoined) onParticipantJoined(data);
  });

  socket.on('participant_left', (data) => {
    if (onParticipantLeft) onParticipantLeft(data);
  });

  socket.on('session_state', (data) => {
    if (onSessionState) onSessionState(data);
  });

  socket.on('statistics', (data) => {
    if (onStatistics) onStatistics(data);
  });

  socket.on('consent_updated', (data) => {
    if (onConsentUpdated) onConsentUpdated(data);
  });

  socket.on('error', (error) => {
    console.error('Socket error:', error);
    if (onError) onError(error);
  });

  return socket;
};

export const disconnectSocket = () => {
  if (socket) {
    socket.disconnect();
    socket = null;
  }
};

export const getSocket = () => socket;

export const emitFrame = (sessionId, participantId, frameData) => {
  if (socket) {
    socket.emit('frame', {
      session_id: sessionId,
      participant_id: participantId,
      frame: frameData,
      timestamp: Date.now() / 1000
    });
  }
};

export const joinSession = (sessionId, participantId, token) => {
  if (socket) {
    socket.emit('join_session', {
      session_id: sessionId,
      participant_id: participantId,
      token: token
    });
  }
};

export const leaveSession = (sessionId, participantId) => {
  if (socket) {
    socket.emit('leave_session', {
      session_id: sessionId,
      participant_id: participantId
    });
  }
};

export const giveConsent = (sessionId, participantId, consent) => {
  if (socket) {
    socket.emit('give_consent', {
      session_id: sessionId,
      participant_id: participantId,
      consent: consent
    });
  }
};

export const requestStatistics = () => {
  if (socket) {
    socket.emit('request_statistics');
  }
};

export const sendWebRTCSignal = (sessionId, fromParticipant, targetParticipant, signal) => {
  if (socket) {
    socket.emit('webrtc_signal', {
      session_id: sessionId,
      from: fromParticipant,
      target: targetParticipant,
      signal: signal
    });
  }
};
