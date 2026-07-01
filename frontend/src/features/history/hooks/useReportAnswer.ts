import { useMutation } from "@tanstack/react-query";

import { historyApi } from "@/features/history/api/history.api";

export function useReportAnswer(historyEntryId: number | null) {
  return useMutation({
    mutationFn: (payload: { reason: "incorrect" | "unclear" | "incomplete" | "irrelevant"; details?: string }) => {
      if (historyEntryId == null) {
        throw new Error("No hay una entrada de historial válida para reportar.");
      }

      return historyApi.reportAnswer(historyEntryId, payload);
    },
  });
}
