export default function Header({ onReset }) {
  return (
    <header className="header">
      <div className="header-brand">
        <div className="header-logo">FB</div>
        <div>
          <h1>FinBase Support</h1>
          <p className="header-subtitle">
            <span className="status-dot" /> Online · AI-powered financial assistance
          </p>
        </div>
      </div>
      <button className="reset-button" onClick={onReset} title="Start a new conversation">
        New chat
      </button>
    </header>
  );
}
