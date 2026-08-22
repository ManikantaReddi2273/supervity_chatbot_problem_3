const SUGGESTIONS = [
  "How do I reset my password?",
  "What is your refund policy?",
  "What does API error 429 mean?",
];

interface EmptyStateProps {
  onPick: (text: string) => void;
}

export function EmptyState({ onPick }: EmptyStateProps) {
  return (
    <div className="empty-state">
      <h2>Hi, I&apos;m Supervity</h2>
      <p className="empty-copy">
        Ask me about billing, technical issues, or account access. If I&apos;m unsure,
        I&apos;ll hand you to a human.
      </p>
      <div className="suggestion-row">
        {SUGGESTIONS.map((item) => (
          <button key={item} type="button" className="suggestion" onClick={() => onPick(item)}>
            {item}
          </button>
        ))}
      </div>
    </div>
  );
}
