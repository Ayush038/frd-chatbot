const API_BASE = process.env.REACT_APP_API_BASE;

/* -------------------------------- */
/* AUTH */
/* -------------------------------- */

export async function loginUser(username, password) {

  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Login failed");
  }

  return res.json();
}

export async function signupUser(data) {

  const res = await fetch(`${API_BASE}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Signup failed");
  }

  return res.json();
}


/* -------------------------------- */
/* CHAT */
/* -------------------------------- */

export async function sendChatMessage(message, token, sessionId) {

  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
    }),
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Chat failed");
  }

  return res.json();
}


/* -------------------------------- */
/* SESSIONS */
/* -------------------------------- */

export async function fetchSessions(token) {

  const res = await fetch(`${API_BASE}/api/sessions`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to fetch sessions");
  }

  return res.json();
}


export async function createSession(token) {

  const res = await fetch(`${API_BASE}/api/sessions`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to create session");
  }

  return res.json();
}


/* -------------------------------- */
/* CHAT HISTORY */
/* -------------------------------- */

export async function fetchChatHistory(sessionId, token) {

  const res = await fetch(
    `${API_BASE}/api/chat-history/${sessionId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Failed to fetch history");
  }

  return res.json();
}