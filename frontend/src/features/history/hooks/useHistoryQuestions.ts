import { useQuery } from "@tanstack/react-query";

import { historyApi } from "@/features/history/api/history.api";
import { queryKeys } from "@/shared/query/keys";

export function useHistoryQuestions(enabled: boolean, manualId?: number) {
  return useQuery({
    queryKey: queryKeys.historyQuestions(manualId),
    queryFn: () => historyApi.listQuestions(manualId),
    enabled,
  });
}
