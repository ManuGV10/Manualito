import type { ManualVisibility } from "@/features/manuals/types/manual.types";
import type { TranslationKey } from "@/shared/i18n";

type ManualVisibilityTranslationKey =
  | "manual.visibility.TEMPORARY"
  | "manual.visibility.PRIVATE"
  | "manual.visibility.PUBLIC";

type TranslateFn = (key: TranslationKey, values?: Record<string, string | number>) => string;

const manualVisibilityKeyByValue: Record<ManualVisibility, ManualVisibilityTranslationKey> = {
  TEMPORARY: "manual.visibility.TEMPORARY",
  PRIVATE: "manual.visibility.PRIVATE",
  PUBLIC: "manual.visibility.PUBLIC",
};

export function getManualVisibilityLabel(t: TranslateFn, visibility: ManualVisibility) {
  return t(manualVisibilityKeyByValue[visibility]);
}
