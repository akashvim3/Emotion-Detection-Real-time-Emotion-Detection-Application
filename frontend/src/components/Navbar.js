import React, { useState } from 'react';
import './Navbar.css';

const Navbar = ({ session, participant, onLeaveSession, isHost }) => {
    const [showDropdown, setShowDropdown] = useState(false);
    const [showSettings, setShowSettings] = useState(false);

    const handleLeaveSession = () => {
        if (window.confirm('Are you sure you want to leave this session?')) {
            onLeaveSession();
        }
    };

    return (
        <nav className="navbar">
            <div className="navbar-brand">
                <div className="brand-logo">
                    <span className="logo-icon">🎭</span>
                    <span className="logo-text">EmotionAI</span>
                </div>
            </div>

            <div className="navbar-center">
                {session && (
                    <div className="session-info">
                        <span className="session-name">{session.name}</span>
                        <span className="session-status">
                            <span className="status-dot active"></span>
                            Live
                        </span>
                    </div>
                )}
            </div>

            <div className="navbar-actions">
                {participant && (
                    <div className="user-info">
                        <div className="user-avatar">
                            {participant.name.charAt(0).toUpperCase()}
                        </div>
                        <span className="user-name">{participant.name}</span>
                        {isHost && <span className="host-badge">Host</span>}
                    </div>
                )}

                <div className="nav-buttons">
                    <button
                        className="nav-btn settings-btn"
                        onClick={() => setShowSettings(!showSettings)}
                        title="Settings"
                    >
                        ⚙️
                    </button>

                    <button
                        className="nav-btn leave-btn"
                        onClick={handleLeaveSession}
                        title="Leave Session"
                    >
                        🚪 Leave
                    </button>
                </div>

                {showSettings && (
                    <div className="settings-dropdown">
                        <div className="dropdown-section">
                            <h4>Session Settings</h4>
                            <label className="setting-item">
                                <input type="checkbox" defaultChecked={session?.consent_required} />
                                <span>Require consent for new participants</span>
                            </label>
                            <label className="setting-item">
                                <input type="checkbox" defaultChecked />
                                <span>Show emotion overlays</span>
                            </label>
                            <label className="setting-item">
                                <input type="checkbox" defaultChecked />
                                <span>Play notification sounds</span>
                            </label>
                        </div>
                        <div className="dropdown-section">
                            <h4>Privacy</h4>
                            <div className="privacy-info">
                                <span className="privacy-label">Mode:</span>
                                <span className="privacy-value">{session?.privacy_mode || 'ephemeral'}</span>
                            </div>
                            <p className="privacy-description">
                                {session?.privacy_mode === 'ephemeral'
                                    ? 'No emotion data is stored permanently.'
                                    : session?.privacy_mode === 'minimal'
                                        ? 'Only aggregated emotions are stored.'
                                        : 'All data is stored for analytics.'}
                            </p>
                        </div>
                    </div>
                )}
            </div>
        </nav>
    );
};

export default Navbar;
