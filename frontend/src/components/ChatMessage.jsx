import SourceReferences from "./SourceReferences.jsx";

export default function ChatMessage({ message }) {
  const { role, text, sources, grounded } = message;
  const isUser = role === "user";

  return (
    <div className={`message-row ${isUser ? "from-user" : "from-assistant"}`}>
      <div className={`message-bubble ${isUser ? "bubble-user" : "bubble-assistant"}`}>
        {!isUser && grounded === false && (
          <div className="unsupported-badge">No matching policy found</div>
        )}
        <p>{text}</p>
        {!isUser && <SourceReferences sources={sources} />}
      </div>
    </div>
  );
}
