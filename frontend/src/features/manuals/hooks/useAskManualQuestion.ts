import { useMutation, useQueryClient } from "@tanstack/react-query";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { queryKeys } from "@/shared/query/keys";

export function useAskManualQuestion(manualId: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (question: string) => manualsApi.askQuestion(manualId, question),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.historyQuestions() }),
        queryClient.invalidateQueries({ queryKey: queryKeys.historyQuestions(manualId) }),
      ]);
    },
  });
}
