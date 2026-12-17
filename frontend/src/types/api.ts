export type Role = "customer" | "support_agent" | "support_manager" | "administrator" | "evaluator";
export type TicketStatus = "open" | "in_progress" | "waiting_for_customer" | "resolved" | "closed";
export type TicketPriority = "low" | "medium" | "high" | "critical";
export type Visibility = "customer_visible" | "internal";
export interface User {
  id: string;
  email: string;
  display_name: string;
  is_active: boolean;
  roles: Role[];
}
export interface Tokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}
export interface Message {
  id: string;
  ticket_id: string;
  author_id: string;
  body: string;
  visibility: Visibility;
  created_at: string;
  updated_at: string;
  edited_at: string | null;
}
export interface Ticket {
  id: string;
  ticket_number: number;
  customer_id: string;
  assigned_agent_id: string | null;
  subject: string;
  description: string;
  category: string | null;
  priority: TicketPriority;
  status: TicketStatus;
  sentiment: "positive" | "neutral" | "negative" | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  closed_at: string | null;
  messages: Message[];
}
export interface TicketPage {
  items: Ticket[];
  total: number;
  page: number;
  page_size: number;
}
export interface AuditEvent {
  id: string;
  actor_user_id: string | null;
  event_type: string;
  entity_type: string;
  entity_id: string | null;
  ticket_id: string | null;
  outcome: string;
  field_changed: string | null;
  previous_value: string | null;
  new_value: string | null;
  details: Record<string, unknown> | null;
  request_id: string | null;
  created_at: string;
}
export interface TicketFilters {
  status?: TicketStatus;
  priority?: TicketPriority;
  category?: string;
  assigned_to_me?: boolean;
  assigned_agent_id?: string;
  customer_id?: string;
  search?: string;
  page?: number;
  page_size?: number;
  sort_by?: "created_at" | "updated_at" | "priority" | "ticket_number";
  sort_order?: "asc" | "desc";
}
export interface AIPrediction {
  prediction_type?: "classification" | "priority" | "sentiment";
  label: string;
  confidence: number | null;
  model_version: string;
  abstained: boolean;
  reason?: string | null;
  prediction_id?: string;
  review_status?: "pending" | "accepted" | "rejected" | "overridden";
}
export interface PredictionReview {
  prediction_id: string;
  review_status: "accepted" | "rejected" | "overridden";
  value: string;
}
export interface TicketSummary {
  problem: string;
  impact: string;
  timeline: string;
  attempted_actions: string[];
  current_status: string;
  open_questions: string[];
  next_step: string;
  model_version: string;
}
export interface RAGAnswer {
  answer: string;
  evidence_status: "supported" | "insufficient_evidence" | "abstained";
  citations: Array<{
    source_id: string;
    source_title: string;
    chunk_id: string;
    quote: string | null;
  }>;
}
export interface ResponseDraft {
  draft: string;
  citations: RAGAnswer["citations"];
  ai_generated: boolean;
}

export interface KnowledgeSource {
  id: string;
  title: string;
  format: "md" | "markdown" | "txt" | "pdf";
  version: string;
  status: "pending" | "indexed" | "active" | "inactive" | "failed";
  uploaded_by: string;
  failure_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeSourcePage {
  items: KnowledgeSource[];
  total: number;
  page: number;
  page_size: number;
}

export interface AssignmentApproval {
  id: string;
  ticket_id: string;
  ticket_number: number | null;
  ticket_subject: string | null;
  proposer_id: string;
  proposer_name: string | null;
  current_assignee_id: string | null;
  proposed_assignee_id: string;
  reason: string;
  status: "pending" | "approved" | "rejected" | "expired";
  reviewer_id: string | null;
  review_comment: string | null;
  execution_result: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface AgentRunResponse {
  response: string;
  tool_activity: string[];
  result: Record<string, unknown> | unknown[] | null;
}
