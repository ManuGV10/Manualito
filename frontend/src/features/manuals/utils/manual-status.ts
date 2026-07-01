import type { ManualRagStatus, ManualStatus } from "@/features/manuals/types/manual.types";
import type { TranslationKey } from "@/shared/i18n";

type ManualStatusTranslationKey =
  | "manual.status.CREATED"
  | "manual.status.UPLOADED"
  | "manual.status.PROCESSING"
  | "manual.status.OCR_RUNNING"
  | "manual.status.OCR_COMPLETED"
  | "manual.status.SUMMARIZING"
  | "manual.status.READY"
  | "manual.status.ERROR";

type TranslateFn = (key: TranslationKey, values?: Record<string, string | number>) => string;

const manualStatusKeyByStatus: Record<ManualStatus, ManualStatusTranslationKey> = {
  CREATED: "manual.status.CREATED",
  UPLOADED: "manual.status.UPLOADED",
  PROCESSING: "manual.status.PROCESSING",
  OCR_RUNNING: "manual.status.OCR_RUNNING",
  OCR_COMPLETED: "manual.status.OCR_COMPLETED",
  READY: "manual.status.READY",
  ERROR: "manual.status.ERROR",
};

export function getManualStatusLabel(
  t: TranslateFn,
  status: ManualStatus,
  ragStatus?: ManualRagStatus,
) {
  if (status === "OCR_COMPLETED" && ragStatus === "READY") {
    return t("manual.status.SUMMARIZING");
  }

  return t(manualStatusKeyByStatus[status]);
}
