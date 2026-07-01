export type ReportReason = "incorrect" | "unclear" | "incomplete" | "irrelevant";

export type HistorySource = {
  vector_id: string;
  page_number: number;
  chunk_index: number;
  distance: number | null;
};

export type HistoryQuestion = {
  id: number;
  manual_id: number;
  manual_title: string;
  question: string;
  answer: string;
  insufficient_context: boolean;
  confidence: number;
  sources: HistorySource[];
  created_at: string;
};

export type AnswerReportPayload = {
  reason: ReportReason;
  details?: string;
};

export type AnswerReport = {
  id: number;
  history_entry_id: number;
  manual_id: number;
  reason: ReportReason;
  details: string | null;
  created_at: string;
};
