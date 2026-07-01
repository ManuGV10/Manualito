import type { Manual, ManualApi } from "@/features/manuals/types/manual.types";
import { API_URL } from "@/shared/utils/env";

const progressLabelByStatus: Record<ManualApi["status"], string> = {
  CREATED: "Manual creado",
  UPLOADED: "Archivo subido",
  PROCESSING: "Preparando procesamiento",
  OCR_RUNNING: "Extrayendo texto",
  OCR_COMPLETED: "Cerrando procesamiento",
  READY: "Listo para consultar",
  ERROR: "Procesamiento con error",
};

export function adaptManual(apiManual: ManualApi): Manual {
  const totalPages = apiManual.total_pages ?? null;
  const processedPages = apiManual.processed_pages ?? null;

  const progress =
    totalPages && processedPages != null && totalPages > 0
      ? Math.min(1, processedPages / totalPages)
      : apiManual.status === "OCR_COMPLETED" && apiManual.rag_status === "READY"
        ? 0.94
      : apiManual.status === "READY"
        ? 1
        : null;

  const progressDetails =
    totalPages && processedPages != null ? ` (${processedPages}/${totalPages} páginas)` : "";

  const canAskQuestions = apiManual.status === "READY";
  const progressLabel =
    apiManual.status === "OCR_COMPLETED" && apiManual.rag_status === "READY"
      ? "Generando resumen canónico"
      : `${progressLabelByStatus[apiManual.status]}${progressDetails}`;
  const publicationState =
    apiManual.visibility === "TEMPORARY"
      ? "TEMPORARY"
      : apiManual.visibility === "PUBLIC"
        ? "PUBLIC"
        : canAskQuestions
          ? "PUBLISHABLE"
          : "PRIVATE_DRAFT";

  return {
    id: apiManual.id,
    ownerId: apiManual.owner_id,
    guestSessionId: apiManual.guest_session_id,
    title: apiManual.title,
    coverUrl:
      apiManual.status === "CREATED"
        ? null
        : `${API_URL}/storage/manual_${apiManual.id}/cover.png`,
    language: apiManual.language,
    status: apiManual.status,
    ragStatus: apiManual.rag_status,
    visibility: apiManual.visibility,
    publicationState,
    progress,
    progressLabel,
    canAskQuestions,
    canRequestPublication: publicationState === "PUBLISHABLE",
    errorMessage: apiManual.error_message,
    ragErrorMessage: apiManual.rag_error_message,
    totalPages,
    processedPages,
    updatedAt: apiManual.updated_at,
  };
}
