import { useState, useCallback } from "react";
import Header from "./components/Header.jsx";
import ChatWindow from "./components/ChatWindow.jsx";
import ChatInput from "./components/ChatInput.jsx";
import ErrorMessage from "./components/ErrorMessage.jsx";
import { sendChatMessage, resetConversation } from "./services/api.js";

function newConversationId() {
  return `session_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

export default function App() {
  const [conversationId, setConversationId] = useState(newConversationId());
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSend = useCallback(
    async (question) => {
      setError(null);
      const userMessage = { id: `${Date.now()}-u`, role: "user", text: question };
      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);

      try {
        const data = await sendChatMessage(question, conversationId);
        const assistantMessage = {
          id: `${Date.now()}-a`,
          role: "assistant",
          text: data.answer,
          sources: data.sources,
          grounded: data.grounded,
        };
        setMessages((prev) => [...prev, assistantMessage]);
      } catch (err) {
        setError(err.message || "Something went wrong. Please try again.");
      } finally {
        setIsLoading(false);
      }
    },
    [conversationId]
  );

  const handleReset = useCallback(async () => {
    try {
      await resetConversation(conversationId);
    } catch {
      // Resetting server-side history is best-effort; a fresh conversation
      // ID below is sufficient even if this call fails.
    }
    setConversationId(newConversationId());
    setMessages([]);
    setError(null);
  }, [conversationId]);

  return (
    <div className="app-shell">
      <Header onReset={handleReset} />
      <ErrorMessage message={error} onDismiss={() => setError(null)} />
      <ChatWindow messages={messages} isLoading={isLoading} onSelectSuggestion={handleSend} />
      <ChatInput onSend={handleSend} disabled={isLoading} />
    </div>
  );
}
