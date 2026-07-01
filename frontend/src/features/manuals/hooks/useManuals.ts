import { useQuery } from "@tanstack/react-query";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { adaptManual } from "@/features/manuals/adapters/manuals.adapters";
import type { ManualStatus } from "@/features/manuals/types/manual.types";
import { queryKeys } from "@/shared/query/keys";

const POLLING_STATUSES = new Set<ManualStatus>([
  "CREATED",
  "UPLOADED",
  "PROCESSING",
  "OCR_RUNNING",
  "OCR_COMPLETED",
]);

type UseManualsOptions = {
  enabled?: boolean;
};

export function useManuals(options?: UseManualsOptions) {
  return useQuery({
    queryKey: queryKeys.manuals,
    enabled: options?.enabled ?? true,
    queryFn: async () => {
      const manuals = await manualsApi.list();
      return manuals.map(adaptManual);
    },
    refetchInterval: (query) =>
      query.state.data?.some((manual) => POLLING_STATUSES.has(manual.status)) ? 3_000 : false,
  });
}
