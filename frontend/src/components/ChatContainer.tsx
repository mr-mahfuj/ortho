import { useState } from "react";
import MessageList from "./MessageList";
import ChatInput from "./ChatInput.tsx";
import "./ChatContainer.css";
import type { Message } from "./types";

const ChatContainer = () => {
  const [messages, setMessages] = useState<Message[]>([]);

  const handleSendMessage = (text: string, image?: string) => {
    if (!text.trim() && !image) return;

    const newMessage: Message = {
      id: Date.now().toString(),
      text,
      image,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, newMessage]);
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>Chat</h1>
      </div>
      <MessageList messages={messages} />
      <ChatInput onSendMessage={handleSendMessage} />
    </div>
  );
};

export default ChatContainer;
