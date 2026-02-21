import React, { useState, useEffect } from 'react';
import './EmotionOverlay.css';

const EmotionOverlay = ({ emotion, participant, showBoundingBox = true }) => {
  const [animationClass, setAnimationClass] = useState('');

  useEffect(() => {
    if (emotion && emotion.dominant) {
      setAnimationClass('emotion-pulse');
      const timer = setTimeout(() => setAnimationClass(''), 600);
      return () => clearTimeout(timer);
    }
  }, [emotion]);

  if (!emotion) return null;

  const getEmotionColor = (emotionName, confidence) => {
    const colors = {
      happy: '#4CAF50',
      sad: '#2196F3',
      angry: '#F44336',
      surprise: '#FF9800',
      fear: '#9C27B0',
      disgust: '#795548',
      contempt: '#607D8B',
      neutral: '#9E9E9E'
    };

    const baseColor = colors[emotionName] || '#9E9E9E';
    const opacity = Math.max(0.6, confidence);

    return `${baseColor}${Math.round(opacity * 255).toString(16).padStart(2, '0')}`;
  };

  const getEmotionIcon = (emotionName) => {
    const icons = {
      happy: '😊',
      sad: '😢',
      angry: '😠',
      surprise: '😮',
      fear: '😨',
      disgust: '🤢',
      contempt: '😏',
      neutral: '😐'
    };

    return icons[emotionName] || '😐';
  };

  const formatConfidence = (confidence) => {
    return Math.round(confidence * 100);
  };

  return (
    <div className="emotion-overlay">
      {/* Bounding Box */}
      {showBoundingBox && emotion.bbox && (
        <div
          className="face-bounding-box"
          style={{
            position: 'absolute',
            left: `${emotion.bbox[0]}px`,
            top: `${emotion.bbox[1]}px`,
            width: `${emotion.bbox[2] - emotion.bbox[0]}px`,
            height: `${emotion.bbox[3] - emotion.bbox[1]}px`,
            border: `2px solid ${getEmotionColor(emotion.dominant, emotion.confidence)}`,
            borderRadius: '4px',
            pointerEvents: 'none'
          }}
        />
      )}

      {/* Emotion Badge */}
      <div className={`emotion-badge ${animationClass}`}>
        <div
          className="emotion-indicator"
          style={{ backgroundColor: getEmotionColor(emotion.dominant, emotion.confidence) }}
        >
          <span className="emotion-icon">
            {getEmotionIcon(emotion.dominant)}
          </span>
          <span className="emotion-label">
            {emotion.dominant}
          </span>
          <span className="emotion-confidence">
            {formatConfidence(emotion.confidence)}%
          </span>
        </div>

        {/* Engagement Meter */}
        {emotion.emotions && emotion.emotions.engagement !== undefined && (
          <div className="engagement-meter">
            <div className="meter-label">Engagement</div>
            <div className="meter-bar">
              <div
                className="meter-fill"
                style={{
                  width: `${emotion.emotions.engagement * 100}%`,
                  backgroundColor: emotion.emotions.engagement > 0.7 ? '#4CAF50' :
                                   emotion.emotions.engagement > 0.4 ? '#FF9800' : '#F44336'
                }}
              />
            </div>
            <div className="meter-value">
              {Math.round(emotion.emotions.engagement * 100)}%
            </div>
          </div>
        )}
      </div>

      {/* Detailed Emotion Breakdown (expandable) */}
      <EmotionDetails emotion={emotion} participant={participant} />
    </div>
  );
};

const EmotionDetails = ({ emotion, participant }) => {
  const [expanded, setExpanded] = useState(false);

  if (!emotion.emotions) return null;

  const emotionList = Object.entries(emotion.emotions)
    .filter(([key]) => !['engagement', 'confusion', 'confidence'].includes(key))
    .sort(([,a], [,b]) => b - a)
    .slice(0, 5); // Top 5 emotions

  return (
    <div className="emotion-details">
      <button
        className="details-toggle"
        onClick={() => setExpanded(!expanded)}
      >
        {expanded ? '▼' : '▶'} Details
      </button>

      {expanded && (
        <div className="emotion-breakdown">
          <div className="breakdown-header">
            <strong>{participant.name}</strong>
          </div>

          <div className="emotion-list">
            {emotionList.map(([emotionName, value]) => (
              <div key={emotionName} className="emotion-item">
                <span className="emotion-name">{emotionName}</span>
                <div className="emotion-bar">
                  <div
                    className="emotion-fill"
                    style={{ width: `${value * 100}%` }}
                  />
                </div>
                <span className="emotion-value">{Math.round(value * 100)}%</span>
              </div>
            ))}
          </div>

          {emotion.emotions.confusion !== undefined && (
            <div className="meta-states">
              <div className="meta-state">
                <span>Confusion: </span>
                <strong>{Math.round(emotion.emotions.confusion * 100)}%</strong>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default EmotionOverlay;
