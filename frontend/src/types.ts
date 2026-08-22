export type ChatAction = "answer" | "escalate";

export type ChatCategory =
  | "billing"
  | "technical"
  | "account_access"
  | "other"
  | string;

export interface ChatApiResponse {
  conversation_id: string;
  category: ChatCategory;
  confidence: number;
  action: ChatAction;
  answer: string | null;
  sources: string[];
  escalation_reason: string | null;
}

export interface UiMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  category?: ChatCategory;
  confidence?: number;
  action?: ChatAction;
  sources?: string[];
  escalationReason?: string | null;
}
