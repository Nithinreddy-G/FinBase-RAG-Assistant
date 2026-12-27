const CATEGORIES = [
  {
    title: "Fixed Deposits",
    subtitle: "Interest rates and maturity",
    question: "What is the minimum fixed deposit amount and the interest rate?",
  },
  {
    title: "Credit Cards",
    subtitle: "Fees and rewards",
    question: "What is the annual fee and cashback on the FinBase Neo card?",
  },
  {
    title: "Personal Loans",
    subtitle: "EMI and foreclosure",
    question: "What is the foreclosure charge for a personal loan?",
  },
  {
    title: "KYC & Security",
    subtitle: "Verification and fraud",
    question: "What documents are accepted for KYC?",
  },
];

export default function SuggestedQuestions({ onSelect }) {
  return (
    <div className="suggested-questions">
      <h2>How can we help you?</h2>
      <p>Ask questions about FinBase financial products and services.</p>
      <div className="category-grid">
        {CATEGORIES.map((cat) => (
          <button
            key={cat.title}
            className="category-card"
            onClick={() => onSelect(cat.question)}
          >
            <strong>{cat.title}</strong>
            <span>{cat.subtitle}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
