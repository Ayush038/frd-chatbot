import { useState, useMemo } from "react";
import { useSession } from "../context/SessionContext";
import { useAuth } from "../auth/AuthContext";
import { createSession, fetchSessions } from "../auth/api";

function Sidebar() {

  const { token } = useAuth();

  const {
    sessions,
    activeSessionId,
    setActiveSessionId,
    setSessionList
  } = useSession();

  const [isCreating, setIsCreating] = useState(false);

  // ------------------------------------------------
  // CHECK IF CURRENT SESSION IS EMPTY
  // ------------------------------------------------

  const currentSession = useMemo(() => {
    return sessions.find(s => s.id === activeSessionId);
  }, [sessions, activeSessionId]);

  const isCurrentSessionEmpty =
    currentSession && currentSession.messages.length === 0;

  // ------------------------------------------------
  // CREATE NEW BACKEND SESSION
  // ------------------------------------------------

  const handleNewChat = async () => {

    if (!token || isCreating) return;

    // 🚫 Prevent duplicate empty sessions
    if (isCurrentSessionEmpty) {
      console.log("Current session is empty — not creating new one.");
      return;
    }

    setIsCreating(true);

    try {

      // 1️⃣ Create session
      const newSession = await createSession(token);

      // 2️⃣ Refetch sessions from backend
      const updatedSessions = await fetchSessions(token);

      // 3️⃣ Merge into context properly
      setSessionList(updatedSessions);

      // 4️⃣ Activate newly created session
      setActiveSessionId(newSession.id);

    } catch (err) {

      console.error("Failed to create session:", err);

      if (err.message?.includes("Unauthorized")) {
        alert("Session expired. Please login again.");
      }

    } finally {
      setIsCreating(false);
    }
  };

  return (
    <div className="sidebar-content">

      <button
        className="new-chat-btn"
        onClick={handleNewChat}
        disabled={isCreating || isCurrentSessionEmpty}
      >
        {isCreating
          ? "Creating..."
          : isCurrentSessionEmpty
            ? "Finish current chat first"
            : "+ New Chat"}
      </button>

      <div className="session-list">

        <h4 className="session-title">
          Previous Sessions
        </h4>

        {sessions.length === 0 && (
          <div className="empty-sessions">
            No sessions yet
          </div>
        )}

        {sessions.map(session => (
          <div
            key={session.id}
            className={`session-item ${
              activeSessionId === session.id
                ? "active-session"
                : ""
            }`}
            onClick={() =>
              setActiveSessionId(session.id)
            }
          >
            {session.id.slice(0, 8)}
          </div>
        ))}

      </div>

    </div>
  );
}

export default Sidebar;