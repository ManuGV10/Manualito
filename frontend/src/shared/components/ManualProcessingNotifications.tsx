import { useEffect, useRef } from "react";

import { useManuals } from "@/features/manuals/hooks/useManuals";
import type { Manual, ManualStatus } from "@/features/manuals/types/manual.types";
import { useI18n } from "@/shared/i18n";
import { useSessionStore } from "@/shared/store/session.store";
import { useUIStore } from "@/shared/store/ui.store";

const POLLING_STATUSES = new Set<ManualStatus>([
  "CREATED",
  "UPLOADED",
  "PROCESSING",
  "OCR_RUNNING",
  "OCR_COMPLETED",
]);

export function ManualProcessingNotifications() {
  const { t } = useI18n();
  const isHydrated = useSessionStore((state) => state.isHydrated);
  const mode = useSessionStore((state) => state.mode);
  const enqueueNotification = useUIStore((state) => state.enqueueNotification);
  const manualsQuery = useManuals({ enabled: isHydrated && mode != null });
  const previousStatusesRef = useRef<Map<number, ManualStatus>>(new Map());
  const initializedRef = useRef(false);

  useEffect(() => {
    if (!isHydrated || mode == null) {
      previousStatusesRef.current = new Map();
      initializedRef.current = false;
    }
  }, [isHydrated, mode]);

  useEffect(() => {
    if (!manualsQuery.data) {
      return;
    }

    const nextStatuses = new Map<number, ManualStatus>(
      manualsQuery.data.map((manual) => [manual.id, manual.status]),
    );

    if (!initializedRef.current) {
      previousStatusesRef.current = nextStatuses;
      initializedRef.current = true;
      return;
    }

    for (const manual of manualsQuery.data) {
      const previousStatus = previousStatusesRef.current.get(manual.id);
      if (!previousStatus || !POLLING_STATUSES.has(previousStatus)) {
        continue;
      }

      if (manual.status === "READY") {
        enqueueNotification({
          id: `manual-ready-${manual.id}-${manual.updatedAt}`,
          manualId: manual.id,
          tone: "success",
          message: t("notifications.manualReady", { title: manual.title }),
        });
      }

      if (manual.status === "ERROR") {
        enqueueNotification({
          id: `manual-error-${manual.id}-${manual.updatedAt}`,
          manualId: manual.id,
          tone: "error",
          message: t("notifications.manualError", { title: manual.title }),
        });
      }
    }

    previousStatusesRef.current = nextStatuses;
  }, [enqueueNotification, manualsQuery.data, t]);

  return null;
}
