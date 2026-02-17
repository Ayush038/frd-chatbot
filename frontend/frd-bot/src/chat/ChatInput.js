import { useState } from "react";

function ChatInput({ onSend, disabled }) {

  const [input, setInput] = useState("");

  const handleSend = () => {
    if (disabled) return;
    if (!input.trim()) return;

    onSend(input);
    setInput("");
  };

  return (
    <div className="input-bar glass">

      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        placeholder="Ask me anything about your outfit..."
        onKeyDown={e => e.key === "Enter" && handleSend()}
        disabled={disabled}
        style={{
          opacity: disabled ? 0.6 : 1,
          cursor: disabled ? "not-allowed" : "text"
        }}
      />

      <button
        onClick={handleSend}
        disabled={disabled}
        style={{
          opacity: disabled ? 0.6 : 1,
          cursor: disabled ? "not-allowed" : "pointer"
        }}
      >
        {disabled ? "..." : "Send"}
      </button>

    </div>
  );
}

export default ChatInput;