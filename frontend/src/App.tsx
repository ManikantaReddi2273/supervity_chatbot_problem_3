import { useEffect, useRef, useState } from "react";
import { sendChatMessage } from "./api";
import { ChatInput } from "./components/ChatInput";
import { EmptyState } from "./components/EmptyState";
import { MessageBubble } from "./components/MessageBubble";
import type { UiMessage } from "./types";

function newId() {
  return crypto.randomUUID();
}

export default function App() {
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function submitMessage(raw: string) {
    const text = raw.trim();
    if (!text || loading) return;

    setError(null);
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: newId(), role: "user", content: text },
    ]);
    setLoading(true);

    try {
      const result = await sendChatMessage(text, conversationId);
      setConversationId(result.conversation_id);

      const assistantContent =
        result.answer ||
        result.escalation_reason ||
        "Happy to help — what would you like to know?";

      setMessages((prev) => [
        ...prev,
        {
          id: newId(),
          role: "assistant",
          content: assistantContent,
          category: result.category,
          confidence: result.confidence,
          action: result.action,
          sources: result.sources,
          escalationReason: result.escalation_reason,
        },
      ]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Something went wrong.";
      setError(message);
    } finally {
      setLoading(false);
    }
  }

  function startNewChat() {
    setMessages([]);
    setConversationId(null);
    setError(null);
    setInput("");
  }

  return (
    <div className="page">
      <header className="topbar">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true" />
          <div>
            <p className="brand">Supervity</p>
            <p className="brand-sub">Support assistant</p>
          </div>
        </div>
        <button type="button" className="ghost-btn" onClick={startNewChat}>
          New chat
        </button>
      </header>

      <main className="chat-shell">
        <section className="thread" aria-live="polite">
          {messages.length === 0 ? (
            <EmptyState onPick={(text) => void submitMessage(text)} />
          ) : (
            messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))
          )}

          {loading && (
            <div className="typing" aria-label="Assistant is thinking">
              <span />
              <span />
              <span />
            </div>
          )}
          <div ref={bottomRef} />
        </section>

        {error && <p className="error-banner">{error}</p>}

        <ChatInput
          value={input}
          disabled={loading}
          onChange={setInput}
          onSubmit={() => void submitMessage(input)}
        />
      </main>
    </div>
  );
}
