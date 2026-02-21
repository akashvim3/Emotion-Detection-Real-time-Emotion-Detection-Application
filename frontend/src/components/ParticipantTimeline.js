import React, { useRef, useEffect, useState } from 'react';
import './ParticipantTimeline.css';

const ParticipantTimeline = ({ data, participants, selectedParticipant }) => {
  const canvasRef = useRef(null);
  const [hoveredPoint, setHoveredPoint] = useState(null);
  const [tooltipPosition, setTooltipPosition] = useState({ x: 0, y: 0 });

  useEffect(() => {
    drawTimeline();
  }, [data, selectedParticipant]);

  const drawTimeline = () => {
    const canvas = canvasRef.current;
    if (!canvas || !data.length) return;

    const ctx = canvas.getContext('2d');
    const { width, height } = canvas;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Filter data based on selected participant
    let filteredData = data;
    if (selectedParticipant !== 'all') {
      filteredData = data.filter(d => d.participant_id === selectedParticipant);
    }

    if (filteredData.length === 0) return;

    // Time range
    const timestamps = filteredData.map(d => new Date(d.timestamp).getTime());
    const minTime = Math.min(...timestamps);
    const maxTime = Math.max(...timestamps);
    const timeRange = maxTime - minTime;

    // Margins
    const margin = { top: 40, right: 40, bottom: 60, left: 60 };
    const chartWidth = width - margin.left - margin.right;
    const chartHeight = height - margin.top - margin.bottom;

    // Draw axes
    drawAxes(ctx, margin, chartWidth, chartHeight, minTime, maxTime);

    // Draw emotion timeline
    if (selectedParticipant === 'all') {
      drawMultiParticipantTimeline(ctx, filteredData, participants, margin, chartWidth, chartHeight, minTime, timeRange);
    } else {
      drawSingleParticipantTimeline(ctx, filteredData, margin, chartWidth, chartHeight, minTime, timeRange);
    }
  };

  const drawAxes = (ctx, margin, chartWidth, chartHeight, minTime, maxTime) => {
    ctx.strokeStyle = '#e0e0e0';
    ctx.lineWidth = 1;

    // Y-axis
    ctx.beginPath();
    ctx.moveTo(margin.left, margin.top);
    ctx.lineTo(margin.left, margin.top + chartHeight);
    ctx.stroke();

    // X-axis
    ctx.beginPath();
    ctx.moveTo(margin.left, margin.top + chartHeight);
    ctx.lineTo(margin.left + chartWidth, margin.top + chartHeight);
    ctx.stroke();

    // Y-axis labels (0% to 100%)
    ctx.fillStyle = '#666';
    ctx.font = '12px Arial';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 10; i++) {
      const y = margin.top + chartHeight - (i / 10) * chartHeight;
      const label = `${i * 10}%`;
      ctx.fillText(label, margin.left - 10, y + 4);

      // Grid lines
      if (i > 0 && i < 10) {
        ctx.strokeStyle = '#f0f0f0';
        ctx.beginPath();
        ctx.moveTo(margin.left, y);
        ctx.lineTo(margin.left + chartWidth, y);
        ctx.stroke();
      }
    }

    // X-axis labels (time)
    ctx.textAlign = 'center';
    const timeSteps = 5;
    for (let i = 0; i <= timeSteps; i++) {
      const x = margin.left + (i / timeSteps) * chartWidth;
      const time = minTime + (i / timeSteps) * (maxTime - minTime);
      const timeLabel = new Date(time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      ctx.fillText(timeLabel, x, margin.top + chartHeight + 20);
    }
  };

  const drawSingleParticipantTimeline = (ctx, data, margin, chartWidth, chartHeight, minTime, timeRange) => {
    const emotions = ['happy', 'sad', 'angry', 'surprise', 'neutral', 'engagement'];
    const colors = {
      happy: '#4CAF50',
      sad: '#2196F3',
      angry: '#F44336',
      surprise: '#FF9800',
      neutral: '#9E9E9E',
      engagement: '#9C27B0'
    };

    emotions.forEach(emotion => {
      const points = data.map(d => {
        const x = margin.left + ((new Date(d.timestamp).getTime() - minTime) / timeRange) * chartWidth;
        const value = d.emotions[emotion] || 0;
        const y = margin.top + chartHeight - (value * chartHeight);
        return { x, y, value, timestamp: d.timestamp };
      }).filter(p => !isNaN(p.y));

      if (points.length < 2) return;

      // Draw line
      ctx.strokeStyle = colors[emotion];
      ctx.lineWidth = 2;
      ctx.beginPath();

      points.forEach((point, i) => {
        if (i === 0) {
          ctx.moveTo(point.x, point.y);
        } else {
          ctx.lineTo(point.x, point.y);
        }
      });

      ctx.stroke();

      // Draw points
      ctx.fillStyle = colors[emotion];
      points.forEach(point => {
        ctx.beginPath();
        ctx.arc(point.x, point.y, 3, 0, 2 * Math.PI);
        ctx.fill();
      });
    });

    // Legend
    drawLegend(ctx, emotions, colors, margin, chartWidth);
  };

  const drawMultiParticipantTimeline = (ctx, data, participants, margin, chartWidth, chartHeight, minTime, timeRange) => {
    const participantColors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3'];

    participants.forEach((participant, index) => {
      const participantData = data.filter(d => d.participant_id === participant.id);

      const engagementPoints = participantData.map(d => {
        const x = margin.left + ((new Date(d.timestamp).getTime() - minTime) / timeRange) * chartWidth;
        const value = d.emotions.engagement || 0;
        const y = margin.top + chartHeight - (value * chartHeight);
        return { x, y, value, timestamp: d.timestamp, participant };
      }).filter(p => !isNaN(p.y));

      if (engagementPoints.length < 2) return;

      // Draw engagement line for this participant
      ctx.strokeStyle = participantColors[index % participantColors.length];
      ctx.lineWidth = 2;
      ctx.beginPath();

      engagementPoints.forEach((point, i) => {
        if (i === 0) {
          ctx.moveTo(point.x, point.y);
        } else {
          ctx.lineTo(point.x, point.y);
        }
      });

      ctx.stroke();

      // Draw points
      ctx.fillStyle = participantColors[index % participantColors.length];
      engagementPoints.forEach(point => {
        ctx.beginPath();
        ctx.arc(point.x, point.y, 3, 0, 2 * Math.PI);
        ctx.fill();
      });
    });

    // Participant legend
    drawParticipantLegend(ctx, participants, participantColors, margin, chartWidth);
  };

  const drawLegend = (ctx, emotions, colors, margin, chartWidth) => {
    ctx.font = '12px Arial';
    ctx.textAlign = 'left';

    const legendY = margin.top - 20;
    let legendX = margin.left;

    emotions.forEach((emotion, index) => {
      // Color square
      ctx.fillStyle = colors[emotion];
      ctx.fillRect(legendX, legendY, 12, 12);

      // Label
      ctx.fillStyle = '#333';
      ctx.fillText(emotion, legendX + 18, legendY + 9);

      legendX += emotion.length * 8 + 35;
    });
  };

  const drawParticipantLegend = (ctx, participants, colors, margin, chartWidth) => {
    ctx.font = '12px Arial';
    ctx.textAlign = 'left';

    const legendY = margin.top - 20;
    let legendX = margin.left;

    participants.forEach((participant, index) => {
      // Color square
      ctx.fillStyle = colors[index % colors.length];
      ctx.fillRect(legendX, legendY, 12, 12);

      // Label
      ctx.fillStyle = '#333';
      ctx.fillText(participant.name, legendX + 18, legendY + 9);

      legendX += participant.name.length * 8 + 35;
    });
  };

  const handleCanvasMouseMove = (event) => {
    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    setTooltipPosition({ x: event.clientX, y: event.clientY });

    // Find nearest data point (simplified)
    // In a real implementation, you'd calculate the actual nearest point
    setHoveredPoint(null);
  };

  const handleCanvasMouseLeave = () => {
    setHoveredPoint(null);
  };

  return (
    <div className="participant-timeline">
      <div className="timeline-controls">
        <div className="metric-selector">
          <label>Showing: </label>
          <span className="metric-label">
            {selectedParticipant === 'all' ? 'Engagement (All Participants)' : 'All Emotions'}
          </span>
        </div>

        {data.length > 0 && (
          <div className="timeline-info">
            <span>📊 {data.length} data points</span>
            <span>⏱️ {formatTimeRange(data)}</span>
          </div>
        )}
      </div>

      <div className="timeline-chart">
        <canvas
          ref={canvasRef}
          width={800}
          height={400}
          onMouseMove={handleCanvasMouseMove}
          onMouseLeave={handleCanvasMouseLeave}
        />

        {hoveredPoint && (
          <div
            className="timeline-tooltip"
            style={{
              left: tooltipPosition.x + 10,
              top: tooltipPosition.y - 40,
              position: 'fixed'
            }}
          >
            <div className="tooltip-content">
              <strong>{hoveredPoint.participant?.name}</strong>
              <p>Engagement: {Math.round(hoveredPoint.value * 100)}%</p>
              <p>{new Date(hoveredPoint.timestamp).toLocaleTimeString()}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const formatTimeRange = (data) => {
  if (data.length === 0) return '';

  const timestamps = data.map(d => new Date(d.timestamp));
  const earliest = new Date(Math.min(...timestamps));
  const latest = new Date(Math.max(...timestamps));

  const duration = latest - earliest;
  const minutes = Math.floor(duration / (1000 * 60));
  const seconds = Math.floor((duration % (1000 * 60)) / 1000);

  return `${minutes}m ${seconds}s`;
};

export default ParticipantTimeline;
WebRTC Hook (frontend/src/hooks/useWebRTC.js)
import { useState, useRef, useCallback, useEffect } from 'react';

export const useWebRTC = (socket) => {
  const [peers, setPeers] = useState({});
  const [localStream, setLocalStream] = useState(null);
  const localStreamRef = useRef(null);
  const peersRef = useRef({});

  const configuration = {
    iceServers: [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' }
    ]
  };

  useEffect(() => {
    localStreamRef.current = localStream;
  }, [localStream]);

  const createPeer = useCallback((participantId, isInitiator = false) => {
    const peer = new RTCPeerConnection(configuration);

    // Add local stream to peer connection
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach(track => {
        peer.addTrack(track, localStreamRef.current);
      });
    }

    // Handle remote stream
    peer.ontrack = (event) => {
      const [remoteStream] = event.streams;
      setPeers(prevPeers => ({
        ...prevPeers,
        [participantId]: {
          ...prevPeers[participantId],
          stream: remoteStream
        }
      }));
    };

    // Handle ICE candidates
    peer.onicecandidate = (event) => {
      if (event.candidate && socket) {
        socket.emit('webrtc_signal', {
          from: 'self', // This should be the actual participant ID
          target: participantId,
          signal: {
            candidate: event.candidate
          }
        });
      }
    };

    // Handle connection state changes
    peer.onconnectionstatechange = () => {
      console.log(`Peer connection with ${participantId}: ${peer.connectionState}`);

      if (peer.connectionState === 'failed' || peer.connectionState === 'disconnected') {
        // Attempt to reconnect
        setTimeout(() => {
          if (peer.connectionState === 'failed') {
            peer.restartIce();
          }
        }, 1000);
      }
    };

    peersRef.current[participantId] = peer;

    return peer;
  }, [socket, localStream]);

  const createOffer = useCallback(async (participantId) => {
    try {
      const peer = createPeer(participantId, true);

      const offer = await peer.createOffer({
        offerToReceiveAudio: true,
        offerToReceiveVideo: true
      });

      await peer.setLocalDescription(offer);

      if (socket) {
        socket.emit('webrtc_signal', {
          from: 'self', // This should be the actual participant ID
          target: participantId,
          signal: offer
        });
      }

      return peer;
    } catch (error) {
      console.error('Error creating offer:', error);
    }
  }, [createPeer, socket]);

  const handleOffer = useCallback(async (participantId, offer) => {
    try {
      const peer = createPeer(participantId, false);

      await peer.setRemoteDescription(new RTCSessionDescription(offer));

      const answer = await peer.createAnswer();
      await peer.setLocalDescription(answer);

      if (socket) {
        socket.emit('webrtc_signal', {
          from: 'self', // This should be the actual participant ID
          target: participantId,
          signal: answer
        });
      }

      return peer;
    } catch (error) {
      console.error('Error handling offer:', error);
    }
  }, [createPeer, socket]);

  const handleAnswer = useCallback(async (participantId, answer) => {
    try {
      const peer = peersRef.current[participantId];
      if (peer) {
        await peer.setRemoteDescription(new RTCSessionDescription(answer));
      }
    } catch (error) {
      console.error('Error handling answer:', error);
    }
  }, []);

  const handleIceCandidate = useCallback(async (participantId, candidate) => {
    try {
      const peer = peersRef.current[participantId];
      if (peer && candidate.candidate) {
        await peer.addIceCandidate(new RTCIceCandidate(candidate));
      }
    } catch (error) {
      console.error('Error handling ICE candidate:', error);
    }
  }, []);

  const closePeer = useCallback((participantId) => {
    const peer = peersRef.current[participantId];
    if (peer) {
      peer.close();
      delete peersRef.current[participantId];

      setPeers(prevPeers => {
        const newPeers = { ...prevPeers };
        delete newPeers[participantId];
        return newPeers;
      });
    }
  }, []);

  const setLocalStreamForPeers = useCallback((stream) => {
    setLocalStream(stream);

    // Add tracks to existing peer connections
    Object.values(peersRef.current).forEach(peer => {
      // Remove existing tracks
      peer.getSenders().forEach(sender => {
        if (sender.track) {
          peer.removeTrack(sender);
        }
      });

      // Add new tracks
      if (stream) {
        stream.getTracks().forEach(track => {
          peer.addTrack(track, stream);
        });
      }
    });
  }, []);

  return {
    peers,
    createOffer,
    handleOffer,
    handleAnswer,
    handleIceCandidate,
    closePeer,
    setLocalStream: setLocalStreamForPeers
  };
};
