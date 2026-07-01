import { useQuery } from "@tanstack/react-query";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { adaptManual } from "@/features/manuals/adapters/manuals.adapters";
import { queryKeys } from "@/shared/query/keys";

const POLLING_STATUSES = new Set(["CREATED", "UPLOADED", "PROCESSING", "OCR_RUNNING", "OCR_COMPLETED"]);

export function useManual(manualId: number) {
  return useQuery({
    queryKey: queryKeys.manualDetail(manualId),
    queryFn: async () => adaptManual(await manualsApi.detail(manualId)),
    refetchInterval: (query) =>
      query.state.data && POLLING_STATUSES.has(query.state.data.status) ? 3_000 : false,
  });
}
