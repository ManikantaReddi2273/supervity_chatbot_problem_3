import type { UiMessage } from "../types";

function categoryLabel(category?: string) {
  if (!category || category === "other") return null;
  return category.replaceAll("_", " ");
}

/** Client-side safety net: never show raw markdown markers. */
function toPlainChatText(text: string) {
  return text
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/__([^_]+)__/g, "$1")
    .replace(/\*+/g, "")
    .replace(/__+/g, "")
    .replace(/`+/g, "")
    .replace(/^#{1,6}\s+/gm, "");
}

interface MessageBubbleProps {
  message: UiMessage;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  if (message.role === "user") {
    return (
      <article className="bubble bubble-user">
        <p>{message.content}</p>
      </article>
    );
  }

  const category = categoryLabel(message.category);
  const showSources = Boolean(message.sources && message.sources.length > 0);
  const body = toPlainChatText(message.content);

  return (
    <article className="bubble bubble-assistant">
      {category && (
        <div className="bubble-meta">
          <span className="pill">{category}</span>
        </div>
      )}

      <div className="answer-body">
        {body.split("\n").map((line, index) => (
          <p key={`${message.id}-line-${index}`}>{line || "\u00A0"}</p>
        ))}
      </div>

      {showSources && (
        <details className="sources">
          <summary>Sources</summary>
          <ul>
            {message.sources!.map((source) => (
              <li key={source}>{source}</li>
            ))}
          </ul>
        </details>
      )}
    </article>
  );
}
