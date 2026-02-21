import React, { useState } from 'react';
import './ConsentModal.css';

const ConsentModal = ({ onConsentGiven, sessionName }) => {
  const [consentGiven, setConsentGiven] = useState(false);
  const [understandPrivacy, setUnderstandPrivacy] = useState(false);
  const [allowDataCollection, setAllowDataCollection] = useState(false);

  const handleSubmit = () => {
    onConsentGiven(consentGiven);
  };

  const canProceed = consentGiven && understandPrivacy;

  return (
    <div className="consent-modal-overlay">
      <div className="consent-modal">
        <div className="modal-header">
          <h2>🔒 Privacy & Consent</h2>
          <p>Before joining "{sessionName}", please review these important details about emotion detection.</p>
        </div>

        <div className="modal-content">
          <div className="section">
            <h3>🤖 What We Analyze</h3>
            <ul>
              <li><strong>Facial Expressions:</strong> We detect emotions like happiness, sadness, anger, surprise, etc.</li>
              <li><strong>Engagement Level:</strong> We measure your attention and involvement in the conversation</li>
              <li><strong>Real-time Processing:</strong> Analysis happens live during your video call</li>
              <li><strong>No Audio Analysis:</strong> We only analyze visual information, not your speech</li>
            </ul>
          </div>

          <div className="section">
            <h3>🛡️ Your Privacy Rights</h3>
            <ul>
              <li><strong>Opt-out Anytime:</strong> You can disable emotion detection at any moment</li>
              <li><strong>No Permanent Storage:</strong> Raw video frames are not stored permanently</li>
              <li><strong>Encrypted Data:</strong> All communication is encrypted and secure</li>
              <li><strong>Limited Retention:</strong> Emotion data is automatically deleted after the session</li>
            </ul>
          </div>

          <div className="section">
            <h3>⚙️ Technical Details</h3>
            <div className="tech-grid">
              <div className="tech-item">
                <strong>Processing Location:</strong>
                <span>Server-side (secure cloud)</span>
              </div>
              <div className="tech-item">
                <strong>Data Encryption:</strong>
                <span>AES-256 encryption</span>
              </div>
              <div className="tech-item">
                <strong>Model Accuracy:</strong>
                <span>~85% accuracy on common emotions</span>
              </div>
              <div className="tech-item">
                <strong>Processing Delay:</strong>
                <span>< 300ms on average</span>
              </div>
            </div>
          </div>

          <div className="section">
            <h3>⚠️ Limitations & Bias Notice</h3>
            <div className="warning-box">
              <p><strong>Important:</strong> AI emotion detection has limitations and may not be 100% accurate. The model may have biases related to age, gender, ethnicity, or cultural expression of emotions. Results should be interpreted as estimates, not definitive assessments of your emotional state.</p>
            </div>
          </div>

          <div className="consent-options">
            <label className="consent-checkbox">
              <input
                type="checkbox"
                checked={consentGiven}
                onChange={(e) => setConsentGiven(e.target.checked)}
              />
              <span className="checkmark"></span>
              <div className="consent-text">
                <strong>I consent to emotion detection and analysis</strong>
                <p>I understand that my facial expressions will be analyzed in real-time to detect emotions and engagement levels.</p>
              </div>
            </label>

            <label className="consent-checkbox">
              <input
                type="checkbox"
                checked={understandPrivacy}
                onChange={(e) => setUnderstandPrivacy(e.target.checked)}
              />
              <span className="checkmark"></span>
              <div className="consent-text">
                <strong>I understand the privacy implications</strong>
                <p>I acknowledge the limitations, potential biases, and privacy considerations of AI-based emotion detection.</p>
              </div>
            </label>

            <label className="consent-checkbox optional">
              <input
                type="checkbox"
                checked={allowDataCollection}
                onChange={(e) => setAllowDataCollection(e.target.checked)}
              />
              <span className="checkmark"></span>
              <div className="consent-text">
                <strong>Allow anonymous data for research (Optional)</strong>
                <p>Help improve the model by contributing anonymous, aggregated emotion patterns for research purposes.</p>
              </div>
            </label>
          </div>
        </div>

        <div className="modal-footer">
          <div className="footer-info">
            <p>🔄 You can change these settings anytime during the session</p>
          </div>

          <div className="footer-buttons">
            <button
              onClick={() => onConsentGiven(false)}
              className="btn-secondary"
            >
              Join Without Detection
            </button>

            <button
              onClick={handleSubmit}
              disabled={!canProceed}
              className={`btn-primary ${canProceed ? 'enabled' : 'disabled'}`}
            >
              {consentGiven ? 'Enable Emotion Detection' : 'Complete Consent'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ConsentModal;
