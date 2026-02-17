import { useEffect, useState, useMemo } from "react";
import {
  sendChatMessage,
  fetchSessions,
  fetchChatHistory
} from "../auth/api";

import { useAuth } from "../auth/AuthContext";
import { useSession } from "../context/SessionContext";

import MessageList from "./MessageList";
import ChatInput from "./ChatInput";

function ChatContainer() {

  const { token } = useAuth();

  const {
    sessions,
    activeSessionId,
    setActiveSessionId,
    setSessionList,
    setMessages,
    addMessage
  } = useSession();

  const [isLoading, setIsLoading] = useState(false);
  const [designCompleted, setDesignCompleted] = useState(false); // 🔥 NEW

  // ------------------------------------------------
  // LOAD USER SESSIONS ON LOGIN
  // ------------------------------------------------

  useEffect(() => {

    if (!token) return;

    async function loadSessions() {
      try {

        const data = await fetchSessions(token);
        setSessionList(data);

        if (data.length > 0) {
          setActiveSessionId(data[0].id);
        }

      } catch (err) {
        console.error("Session load failed:", err);
      }
    }

    loadSessions();

  }, [token]);

  // ------------------------------------------------
  // LOAD CHAT HISTORY WHEN SESSION CHANGES
  // ------------------------------------------------

  useEffect(() => {

    if (!activeSessionId || !token) return;

    async function loadHistory() {
      try {

        setMessages(activeSessionId, []);
        setDesignCompleted(false); // 🔥 reset when session changes

        const history = await fetchChatHistory(
          activeSessionId,
          token
        );

        const formatted = history.flatMap(item => ([
          { role: "user", text: item.user_msg },
          { role: "bot", text: item.bot_msg }
        ]));

        setMessages(activeSessionId, formatted);

      } catch (err) {
        console.error("History load failed:", err);
      }
    }

    loadHistory();

  }, [activeSessionId, token]);

  // ------------------------------------------------
  // ACTIVE SESSION
  // ------------------------------------------------

  const activeSession =
    sessions.find(s => s.id === activeSessionId);

  const messages = activeSession?.messages || [];

  // ------------------------------------------------
  // DISPLAY MESSAGES (WITH THINKING LOADER)
  // ------------------------------------------------

  const displayMessages = useMemo(() => {

    if (!isLoading) return messages;

    return [
      ...messages,
      {
        role: "bot",
        text: "Thinking...",
        typing: true
      }
    ];

  }, [messages, isLoading]);

  // ------------------------------------------------
  // SEND MESSAGE
  // ------------------------------------------------

  const sendMessage = async (text) => {

    if (!token || isLoading || !activeSessionId || designCompleted) return;

    addMessage(activeSessionId, {
      role: "user",
      text
    });

    setIsLoading(true);

    try {

      const res = await sendChatMessage(
        text,
        token,
        activeSessionId
      );

      addMessage(activeSessionId, {
        role: "bot",
        text: res.response
      });

      // 🔥 Detect final design
      if (res.design_complete) {
        setDesignCompleted(true);
      }

    } catch {

      addMessage(activeSessionId, {
        role: "bot",
        text: "⚠️ Server error. Please try again."
      });

    } finally {
      setIsLoading(false);
    }
  };

  // ------------------------------------------------
  // SAVE DESIGN HANDLER (UI ONLY FOR NOW)
  // ------------------------------------------------

  const handleSaveDesign = () => {
    alert("Design saved successfully 🎉");
    setDesignCompleted(false); // optional reset
  };

  // ------------------------------------------------
  // UI GUARD
  // ------------------------------------------------

  if (!activeSessionId) {
    return (
      <div style={{ padding: 40, opacity: 0.6 }}>
        Please create or select a session to start chatting.
      </div>
    );
  }

  return (
    <>
      <MessageList messages={displayMessages} />

      {designCompleted && (
        <div style={{ padding: 20, textAlign: "center" }}>
          <button
            className="new-chat-btn"
            onClick={handleSaveDesign}
          >
            💾 Save This Design
          </button>
        </div>
      )}

      <ChatInput
        onSend={sendMessage}
        disabled={
          isLoading ||
          !activeSessionId ||
          designCompleted   // 🔥 disables chat
        }
      />
    </>
  );
}

export default ChatContainer;