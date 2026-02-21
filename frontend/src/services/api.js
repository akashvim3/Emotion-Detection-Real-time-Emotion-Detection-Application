const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

class ApiError extends Error {
  constructor(message, status, data) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

const handleResponse = async (response) => {
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new ApiError(
      errorData.error || `HTTP ${response.status}: ${response.statusText}`,
      response.status,
      errorData
    );
  }
  return response.json();
};

const apiRequest = async (endpoint, options = {}) => {
  const url = `${API_BASE_URL}${endpoint}`;

  const defaultOptions = {
    headers: {
      'Content-Type': 'application/json',
    },
  };

  // Add authorization header if token is stored
  const token = localStorage.getItem('access_token');
  if (token) {
    defaultOptions.headers.Authorization = `Bearer ${token}`;
  }

  const config = {
    ...defaultOptions,
    ...options,
    headers: {
      ...defaultOptions.headers,
      ...options.headers,
    },
  };

  try {
    const response = await fetch(url, config);
    return await handleResponse(response);
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError(`Network error: ${error.message}`, 0);
  }
};

// Session API
export const createSession = async (sessionData) => {
  const response = await apiRequest('/sessions', {
    method: 'POST',
    body: JSON.stringify(sessionData),
  });

  // Store access token
  if (response.access_token) {
    localStorage.setItem('access_token', response.access_token);
  }

  return response;
};

export const getSession = async (sessionId) => {
  return apiRequest(`/sessions/${sessionId}`);
};

export const updateSession = async (sessionId, sessionData) => {
  return apiRequest(`/sessions/${sessionId}`, {
    method: 'PUT',
    body: JSON.stringify(sessionData),
  });
};

export const deleteSession = async (sessionId) => {
  return apiRequest(`/sessions/${sessionId}`, {
    method: 'DELETE',
  });
};

export const joinSession = async (sessionId, participantData) => {
  const response = await apiRequest(`/sessions/${sessionId}/participants`, {
    method: 'POST',
    body: JSON.stringify(participantData),
  });

  // Store access token
  if (response.access_token) {
    localStorage.setItem('access_token', response.access_token);
  }

  return response;
};

export const getSessionAnalytics = async (sessionId) => {
  return apiRequest(`/sessions/${sessionId}/analytics`);
};

// Participant API
export const updateParticipant = async (participantId, participantData) => {
  return apiRequest(`/participants/${participantId}`, {
    method: 'PUT',
    body: JSON.stringify(participantData),
  });
};

export const removeParticipant = async (participantId) => {
  return apiRequest(`/participants/${participantId}`, {
    method: 'DELETE',
  });
};

// Models API
export const loadModel = async (modelData) => {
  return apiRequest('/models/load', {
    method: 'POST',
    body: JSON.stringify(modelData),
  });
};

export const getModelInfo = async () => {
  return apiRequest('/models/info');
};

export const getModelStatistics = async () => {
  return apiRequest('/models/statistics');
};

// Utility functions
export const isLoggedIn = () => {
  const token = localStorage.getItem('access_token');
  return !!token;
};

export const logout = () => {
  localStorage.removeItem('access_token');
  window.location.reload();
};

export const getCurrentUser = () => {
  const token = localStorage.getItem('access_token');
  if (!token) return null;

  try {
    // Decode JWT token (simple base64 decode, not secure validation)
    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.sub;
  } catch (error) {
    console.error('Error decoding token:', error);
    return null;
  }
};

// Export the ApiError class for error handling in components
export { ApiError };
