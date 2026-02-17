function MessageBubble({ message }) {

  const isTyping = message.typing;

  return (
    <div
      className={`message ${message.role} ${isTyping ? "typing" : ""}`}
    >
      {isTyping ? (
        <span className="typing-dots">
          <span>.</span>
          <span>.</span>
          <span>.</span>
        </span>
      ) : (
        message.text
      )}
    </div>
  );
}

export default MessageBubble;