import { useQuery } from "@tanstack/react-query";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { queryKeys } from "@/shared/query/keys";

export function useManualSummary(manualId: number, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.manualSummary(manualId),
    queryFn: () => manualsApi.summary(manualId),
    enabled,
    staleTime: 60_000,
  });
}
