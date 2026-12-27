import { useEffect, useRef } from "react";
import ChatMessage from "./ChatMessage.jsx";
import LoadingIndicator from "./LoadingIndicator.jsx";
import SuggestedQuestions from "./SuggestedQuestions.jsx";

export default function ChatWindow({ messages, isLoading, onSelectSuggestion }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  return (
    <div className="chat-window">
      {messages.length === 0 && <SuggestedQuestions onSelect={onSelectSuggestion} />}

      <div className="message-row from-assistant">
        <div className="message-bubble bubble-assistant">
          <p>Hello! Ask me anything about FinBase's financial products and services.</p>
        </div>
      </div>

      {messages.map((m) => (
        <ChatMessage key={m.id} message={m} />
      ))}

      {isLoading && <LoadingIndicator />}
      <div ref={bottomRef} />
    </div>
  );
}
