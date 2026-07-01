export type ManualStatus =
  | "CREATED"
  | "UPLOADED"
  | "PROCESSING"
  | "OCR_RUNNING"
  | "OCR_COMPLETED"
  | "READY"
  | "ERROR";

export type ManualRagStatus = "NOT_STARTED" | "INDEXING" | "READY" | "ERROR";

export type ManualVisibility = "TEMPORARY" | "PRIVATE" | "PUBLIC";
export type ManualPublicationState =
  | "TEMPORARY"
  | "PRIVATE_DRAFT"
  | "PUBLISHABLE"
  | "PUBLIC";

export type ManualApi = {
  id: number;
  owner_id: number | null;
  guest_session_id: number | null;
  title: string;
  language: string | null;
  status: ManualStatus;
  rag_status: ManualRagStatus;
  visibility: ManualVisibility;
  storage_path: string | null;
  error_message: string | null;
  rag_error_message: string | null;
  total_pages: number | null;
  processed_pages: number | null;
  created_at: string;
  updated_at: string;
};

export type Manual = {
  id: number;
  ownerId: number | null;
  guestSessionId: number | null;
  title: string;
  coverUrl: string | null;
  language: string | null;
  status: ManualStatus;
  ragStatus: ManualRagStatus;
  visibility: ManualVisibility;
  publicationState: ManualPublicationState;
  progress: number | null;
  progressLabel: string;
  canAskQuestions: boolean;
  canRequestPublication: boolean;
  errorMessage: string | null;
  ragErrorMessage: string | null;
  totalPages: number | null;
  processedPages: number | null;
  updatedAt: string;
};

export type ManualPage = {
  id: number;
  manual_id: number;
  page_number: number;
  image_path: string | null;
  ocr_text: string | null;
  clean_text: string | null;
  created_at: string;
  updated_at: string;
};

export type ManualSummary = {
  manual_id: number;
  summary: string;
  objective: string | null;
  setup: string | null;
  turn_flow: string | null;
  scoring_or_win_condition: string | null;
  important_rules: string[];
  ambiguities_or_missing_info: string[];
};

export type ManualAnswerSource = {
  vector_id: string;
  page_number: number;
  chunk_index: number;
  distance: number | null;
};

export type ManualAnswer = {
  manual_id: number;
  question: string;
  answer: string;
  insufficient_context: boolean;
  confidence: number;
  sources: ManualAnswerSource[];
  history_entry_id: number | null;
};

export type ManualAudio = {
  audio_url: string;
  mime_type: string;
  cache_hit: boolean;
};
