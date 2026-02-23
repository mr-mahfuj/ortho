import { useEffect, useRef } from "react";
import type { Message } from "./types.ts";
import "./MessageList.css";

interface MessageListProps {
  messages: Message[];
}

const MessageList = ({ messages }: MessageListProps) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  return (
    <div className="message-list">
      {messages.length === 0 ? (
        <div className="empty-state">
          <p>Start a conversation by typing a message or uploading an image</p>
        </div>
      ) : (
        messages.map((message) => (
          <div key={message.id} className="message">
            {message.image && (
              <div className="message-image">
                <img src={message.image} alt="Uploaded" />
              </div>
            )}
            {message.text && <div className="message-text">{message.text}</div>}
            <div className="message-timestamp">
              {message.timestamp.toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit",
              })}
            </div>
          </div>
        ))
      )}
      <div ref={messagesEndRef} />
    </div>
  );
};

export default MessageList;
