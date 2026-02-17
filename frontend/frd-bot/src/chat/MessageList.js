import { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble";

function MessageList({ messages }) {

  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages]);

  return (
    <div className="messages">
      {messages.map((msg, i) => (
        <MessageBubble
          key={i}
          message={msg}
        />
      ))}

      <div ref={bottomRef} />
    </div>
  );
}

export default MessageList;