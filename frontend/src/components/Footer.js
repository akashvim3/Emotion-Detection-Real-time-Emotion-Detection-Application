import React, { useState } from 'react';
import './Footer.css';

const Footer = ({ session, participants, emotionData }) => {
    const [showHelp, setShowHelp] = useState(false);
    const [showAbout, setShowAbout] = useState(false);

    const getActiveParticipants = () => {
        return participants.filter(p => p.is_active).length;
    };

    const getTotalEmotionDetections = () => {
        return Object.keys(emotionData).length;
    };

    return (
        <footer className="footer">
            <div className="footer-left">
                <div className="footer-stat">
                    <span className="stat-icon">👥</span>
                    <span className="stat-value">{getActiveParticipants()}</span>
                    <span className="stat-label">Participants</span>
                </div>

                <div className="footer-stat">
                    <span className="stat-icon">📊</span>
                    <span className="stat-value">{getTotalEmotionDetections()}</span>
                    <span className="stat-label">Detections</span>
                </div>

                {session && (
                    <div className="footer-stat">
                        <span className="stat-icon">🔒</span>
                        <span className="stat-value">{session.privacy_mode || 'ephemeral'}</span>
                        <span className="stat-label">Privacy</span>
                    </div>
                )}
            </div>

            <div className="footer-center">
                <span className="copyright">
                    © 2024 EmotionAI - Real-time Emotion Detection
                </span>
            </div>

            <div className="footer-right">
                <button
                    className="footer-btn"
                    onClick={() => setShowHelp(!showHelp)}
                >
                    ❓ Help
                </button>

                <button
                    className="footer-btn"
                    onClick={() => setShowAbout(!showAbout)}
                >
                    ℹ️ About
                </button>

                {showHelp && (
                    <div className="footer-dropdown help-dropdown">
                        <h4>Quick Help</h4>
                        <div className="help-item">
                            <strong>How do I join?</strong>
                            <p>Enter the Session ID and secret code provided by the host.</p>
                        </div>
                        <div className="help-item">
                            <strong>Why is my camera not working?</strong>
                            <p>Check your browser permissions and ensure no other app is using the camera.</p>
                        </div>
                        <div className="help-item">
                            <strong>How do emotions get detected?</strong>
                            <p>Our AI analyzes facial expressions in real-time from your video feed.</p>
                        </div>
                    </div>
                )}

                {showAbout && (
                    <div className="footer-dropdown about-dropdown">
                        <h4>About EmotionAI</h4>
                        <p>Advanced real-time emotion detection powered by deep learning.</p>
                        <div className="about-features">
                            <div className="feature">
                                <span className="feature-icon">🤖</span>
                                <span>AI-Powered</span>
                            </div>
                            <div className="feature">
                                <span className="feature-icon">🔒</span>
                                <span>Privacy First</span>
                            </div>
                            <div className="feature">
                                <span className="feature-icon">⚡</span>
                                <span>Real-time</span>
                            </div>
                        </div>
                        <div className="version-info">
                            Version 1.0.0
                        </div>
                    </div>
                )}
            </div>
        </footer>
    );
};

export default Footer;
