export default function LoadingIndicator() {
  return (
    <div className="message-row from-assistant">
      <div className="message-bubble bubble-assistant loading-bubble">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
    </div>
  );
}
