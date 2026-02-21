import React, { useState, useEffect, useRef } from 'react';
import ParticipantTimeline from './ParticipantTimeline';
import { getSessionAnalytics } from '../services/api';
import './Dashboard.css';

const Dashboard = ({ session, participants, emotionData, isHost }) => {
  const [analytics, setAnalytics] = useState(null);
  const [selectedView, setSelectedView] = useState('realtime');
  const [selectedParticipant, setSelectedParticipant] = useState('all');
  const [timeRange, setTimeRange] = useState('5min');
  const updateInterval = useRef(null);

  useEffect(() => {
    if (session) {
      loadAnalytics();

      // Update analytics every 30 seconds
      updateInterval.current = setInterval(loadAnalytics, 30000);

      return () => {
        if (updateInterval.current) {
          clearInterval(updateInterval.current);
        }
      };
    }
  }, [session]);

  const loadAnalytics = async () => {
    try {
      if (session) {
        const data = await getSessionAnalytics(session.id);
        setAnalytics(data);
      }
    } catch (error) {
      console.error('Failed to load analytics:', error);
    }
  };

  const getCurrentEmotions = () => {
    return participants.map(participant => {
      const data = emotionData[participant.id];
      const emotion = data?.faces?.[0];

      return {
        participant,
        emotion: emotion ? {
          dominant: emotion.dominant_emotion,
          confidence: emotion.dominant_confidence,
          engagement: emotion.emotions?.engagement || 0,
          timestamp: data.timestamp
        } : null
      };
    });
  };

  const getAggregateStats = () => {
    const currentEmotions = getCurrentEmotions();
    const activeParticipants = currentEmotions.filter(p => p.emotion);

    if (activeParticipants.length === 0) {
      return {
        avgEngagement: 0,
        dominantEmotion: 'neutral',
        participantsActive: 0
      };
    }

    const avgEngagement = activeParticipants.reduce((sum, p) =>
      sum + p.emotion.engagement, 0) / activeParticipants.length;

    // Count emotion frequencies
    const emotionCounts = {};
    activeParticipants.forEach(p => {
      const emotion = p.emotion.dominant;
      emotionCounts[emotion] = (emotionCounts[emotion] || 0) + 1;
    });

    const dominantEmotion = Object.entries(emotionCounts)
      .sort(([,a], [,b]) => b - a)[0]?.[0] || 'neutral';

    return {
      avgEngagement: avgEngagement * 100,
      dominantEmotion,
      participantsActive: activeParticipants.length
    };
  };

  const renderRealtimeView = () => {
    const stats = getAggregateStats();
    const currentEmotions = getCurrentEmotions();

    return (
      <div className="realtime-dashboard">
        {/* Summary Cards */}
        <div className="summary-cards">
          <div className="summary-card engagement">
            <div className="card-icon">📊</div>
            <div className="card-content">
              <div className="card-value">{Math.round(stats.avgEngagement)}%</div>
              <div className="card-label">Avg Engagement</div>
            </div>
          </div>

          <div className="summary-card emotion">
            <div className="card-icon">😊</div>
            <div className="card-content">
              <div className="card-value">{stats.dominantEmotion}</div>
              <div className="card-label">Dominant Emotion</div>
            </div>
          </div>

          <div className="summary-card participants">
            <div className="card-icon">👥</div>
            <div className="card-content">
              <div className="card-value">{stats.participantsActive}/{participants.length}</div>
              <div className="card-label">Active Participants</div>
            </div>
          </div>
        </div>

        {/* Live Participant Grid */}
        <div className="live-participants">
          <h3>Live Emotions</h3>
          <div className="participant-grid">
            {currentEmotions.map(({ participant, emotion }) => (
              <div key={participant.id} className="participant-card">
                <div className="participant-avatar">
                  {participant.name.charAt(0).toUpperCase()}
                </div>
                <div className="participant-info">
                  <div className="participant-name">{participant.name}</div>
                  {emotion ? (
                    <div className="current-emotion">
                      <span className="emotion-dominant">{emotion.dominant}</span>
                      <div className="engagement-bar">
                        <div
                          className="engagement-fill"
                          style={{ width: `${emotion.engagement * 100}%` }}
                        />
                      </div>
                      <span className="engagement-text">
                        {Math.round(emotion.engagement * 100)}% engaged
                      </span>
                    </div>
                  ) : (
                    <div className="no-data">No data</div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Real-time Chart */}
        <div className="realtime-chart">
          <EngagementChart
            emotionData={emotionData}
            participants={participants}
            timeRange={timeRange}
          />
        </div>
      </div>
    );
  };

  const renderAnalyticsView = () => {
    if (!analytics) {
      return <div className="loading">Loading analytics...</div>;
    }

    return (
      <div className="analytics-dashboard">
        {/* Session Summary */}
        <div className="session-summary">
          <h3>Session Summary</h3>
          <div className="summary-grid">
            <div className="summary-item">
              <label>Total Data Points:</label>
              <value>{analytics.session_summary.total_data_points.toLocaleString()}</value>
            </div>
            <div className="summary-item">
              <label>Average Engagement:</label>
              <value>{Math.round(analytics.session_summary.avg_engagement * 100)}%</value>
            </div>
            <div className="summary-item">
              <label>Session Duration:</label>
              <value>{formatDuration(Date.now() - new Date(session.created_at).getTime())}</value>
            </div>
          </div>
        </div>

        {/* Participant Analytics */}
        <div className="participant-analytics">
          <h3>Participant Analytics</h3>
          <div className="analytics-controls">
            <select
              value={selectedParticipant}
              onChange={(e) => setSelectedParticipant(e.target.value)}
            >
              <option value="all">All Participants</option>
              {participants.map(p => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>

          {selectedParticipant === 'all' ? (
            <ParticipantComparison analytics={analytics} />
          ) : (
            <SingleParticipantAnalysis
              participant={participants.find(p => p.id === selectedParticipant)}
              analytics={analytics}
            />
          )}
        </div>

        {/* Timeline View */}
        <div className="timeline-section">
          <h3>Emotion Timeline</h3>
          <ParticipantTimeline
            data={analytics.timeline}
            participants={participants}
            selectedParticipant={selectedParticipant}
          />
        </div>
      </div>
    );
  };

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <h2>{session.name} - Dashboard</h2>

        <div className="dashboard-controls">
          <div className="view-selector">
            <button
              className={selectedView === 'realtime' ? 'active' : ''}
              onClick={() => setSelectedView('realtime')}
            >
              Real-time
            </button>
            <button
              className={selectedView === 'analytics' ? 'active' : ''}
              onClick={() => setSelectedView('analytics')}
            >
              Analytics
            </button>
          </div>

          {selectedView === 'realtime' && (
            <select
              value={timeRange}
              onChange={(e) => setTimeRange(e.target.value)}
              className="time-range-selector"
            >
              <option value="1min">Last 1 minute</option>
              <option value="5min">Last 5 minutes</option>
              <option value="15min">Last 15 minutes</option>
              <option value="30min">Last 30 minutes</option>
            </select>
          )}

          {isHost && (
            <button onClick={loadAnalytics} className="refresh-btn">
              🔄 Refresh
            </button>
          )}
        </div>
      </div>

      <div className="dashboard-content">
        {selectedView === 'realtime' ? renderRealtimeView() : renderAnalyticsView()}
      </div>
    </div>
  );
};

const EngagementChart = ({ emotionData, participants, timeRange }) => {
  const [chartData, setChartData] = useState([]);
  const canvasRef = useRef(null);

  useEffect(() => {
    updateChartData();
    const interval = setInterval(updateChartData, 1000);
    return () => clearInterval(interval);
  }, [emotionData, participants, timeRange]);

  const updateChartData = () => {
    const now = Date.now();
    const timeRangeMs = {
      '1min': 60 * 1000,
      '5min': 5 * 60 * 1000,
      '15min': 15 * 60 * 1000,
      '30min': 30 * 60 * 1000
    }[timeRange];

    const newData = participants.map(participant => {
      const data = emotionData[participant.id];
      const engagement = data?.faces?.[0]?.emotions?.engagement || 0;
      const timestamp = data?.timestamp || now;

      return {
        participant: participant.name,
        engagement: engagement * 100,
        timestamp
      };
    }).filter(d => now - d.timestamp < timeRangeMs);

    setChartData(newData);
  };

  useEffect(() => {
    drawChart();
  }, [chartData]);

  const drawChart = () => {
    const canvas = canvasRef.current;
    if (!canvas || chartData.length === 0) return;

    const ctx = canvas.getContext('2d');
    const { width, height } = canvas;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Draw engagement lines for each participant
    const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3'];

    participants.forEach((participant, index) => {
      const participantData = chartData.filter(d => d.participant === participant.name)
        .sort((a, b) => a.timestamp - b.timestamp)
        .slice(-20); // Last 20 data points

      if (participantData.length < 2) return;

      ctx.strokeStyle = colors[index % colors.length];
      ctx.lineWidth = 2;
      ctx.beginPath();

      participantData.forEach((point, i) => {
        const x = (i / (participantData.length - 1)) * width;
        const y = height - (point.engagement / 100) * height;

        if (i === 0) {
          ctx.moveTo(x, y);
        } else {
          ctx.lineTo(x, y);
        }
      });

      ctx.stroke();
    });
  };

  return (
    <div className="engagement-chart">
      <h4>Engagement Over Time</h4>
      <canvas
        ref={canvasRef}
        width={400}
        height={200}
        className="chart-canvas"
      />
      <div className="chart-legend">
        {participants.map((participant, index) => (
          <div key={participant.id} className="legend-item">
            <div
              className="legend-color"
              style={{ backgroundColor: ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3'][index % 6] }}
            />
            <span>{participant.name}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

const ParticipantComparison = ({ analytics }) => {
  return (
    <div className="participant-comparison">
      <div className="comparison-table">
        <div className="table-header">
          <div>Participant</div>
          <div>Avg Happy</div>
          <div>Avg Engagement</div>
          <div>Data Points</div>
        </div>

        {analytics.participant_summaries.map(summary => (
          <div key={summary.participant.id} className="table-row">
            <div className="participant-cell">
              <div className="participant-avatar">
                {summary.participant.name.charAt(0)}
              </div>
              <span>{summary.participant.name}</span>
            </div>
            <div>{Math.round(summary.averages.happy * 100)}%</div>
            <div>{Math.round(summary.averages.engagement * 100)}%</div>
            <div>{summary.data_points}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

const SingleParticipantAnalysis = ({ participant, analytics }) => {
  const participantSummary = analytics.participant_summaries
    .find(s => s.participant.id === participant.id);

  if (!participantSummary) {
    return <div>No data available for this participant</div>;
  }

  const emotions = Object.entries(participantSummary.averages)
    .filter(([key]) => !['engagement', 'confusion'].includes(key))
    .sort(([,a], [,b]) => b - a);

  return (
    <div className="single-participant-analysis">
      <div className="participant-header">
        <div className="participant-avatar large">
          {participant.name.charAt(0)}
        </div>
        <div className="participant-details">
          <h4>{participant.name}</h4>
          <p>Data points: {participantSummary.data_points}</p>
        </div>
      </div>

      <div className="emotion-breakdown">
        <h5>Average Emotions</h5>
        <div className="emotion-bars">
          {emotions.map(([emotion, value]) => (
            <div key={emotion} className="emotion-bar-item">
              <label>{emotion}</label>
              <div className="bar-container">
                <div
                  className="bar-fill"
                  style={{ width: `${value * 100}%` }}
                />
              </div>
              <span>{Math.round(value * 100)}%</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

const formatDuration = (ms) => {
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);

  if (hours > 0) {
    return `${hours}h ${minutes % 60}m`;
  } else {
    return `${minutes}m ${seconds % 60}s`;
  }
};

export default Dashboard;
