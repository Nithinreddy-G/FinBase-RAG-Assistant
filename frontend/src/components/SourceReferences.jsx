const DOCUMENT_LABELS = {
  "sample_1.pdf": "Fixed Deposits & Wealth Products",
  "sample_2.pdf": "Payments, UPI & Refund Settlement",
  "sample_3.pdf": "Credit Cards",
  "sample_4.pdf": "Savings Accounts & Banking Operations",
  "sample_5.pdf": "Personal Loans",
  "sample_6.pdf": "KYC, Compliance & Security",
};

export default function SourceReferences({ sources }) {
  if (!sources || sources.length === 0) return null;

  return (
    <div className="sources">
      <div className="sources-label">Sources</div>
      <div className="sources-list">
        {sources.map((s, i) => (
          <div className="source-card" key={`${s.document}-${s.page}-${i}`}>
            <div className="source-doc">{DOCUMENT_LABELS[s.document] || s.document}</div>
            <div className="source-meta">
              {s.document}
              {s.page != null ? ` · page ${s.page}` : ""}
            </div>
            {s.section && <div className="source-section">{s.section}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}
