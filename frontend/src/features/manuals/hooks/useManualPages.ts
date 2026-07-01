import { useQuery } from "@tanstack/react-query";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { queryKeys } from "@/shared/query/keys";

export function useManualPages(
  manualId: number,
  enabled = true,
  refetchInterval: number | false = false,
) {
  return useQuery({
    queryKey: queryKeys.manualPages(manualId),
    queryFn: () => manualsApi.pages(manualId),
    enabled,
    refetchInterval,
  });
}
