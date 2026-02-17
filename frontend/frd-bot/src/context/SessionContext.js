import { createContext, useContext, useState } from "react";

const SessionContext = createContext();

export function SessionProvider({ children }) {

  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);

  // ------------------------------------------------
  // INITIALIZE / MERGE SESSION LIST
  // ------------------------------------------------

  const setSessionList = (sessionList) => {

    setSessions(prev => {

      const existingMap = new Map(
        prev.map(s => [s.id, s])
      );

      const merged = sessionList.map(session => {

        const existing = existingMap.get(session.id);

        return {
          id: session.id,
          created_at: session.created_at,
          messages: existing?.messages || []
        };
      });

      return merged;
    });
  };

  // ------------------------------------------------
  // SET FULL MESSAGE LIST FOR A SESSION
  // ------------------------------------------------

  const setMessages = (sessionId, messages) => {

    setSessions(prev =>
      prev.map(session =>
        session.id === sessionId
          ? { ...session, messages }
          : session
      )
    );
  };

  // ------------------------------------------------
  // APPEND MESSAGE
  // ------------------------------------------------

  const addMessage = (sessionId, message) => {

    setSessions(prev =>
      prev.map(session =>
        session.id === sessionId
          ? {
              ...session,
              messages: [...session.messages, message]
            }
          : session
      )
    );
  };

  return (
    <SessionContext.Provider
      value={{
        sessions,
        activeSessionId,
        setActiveSessionId,
        setSessionList,
        setMessages,
        addMessage
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  return useContext(SessionContext);
}