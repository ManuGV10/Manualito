import { endpoints } from "@/shared/api/endpoints";
import { apiRequest } from "@/shared/api/client";
import type {
  AnswerReport,
  AnswerReportPayload,
  HistoryQuestion,
} from "@/features/history/types/history.types";

export const historyApi = {
  listQuestions: (manualId?: number) =>
    apiRequest<HistoryQuestion[]>(endpoints.historyQuestions, {
      query: { manual_id: manualId },
    }),
  reportAnswer: (historyEntryId: number, payload: AnswerReportPayload) =>
    apiRequest<AnswerReport>(endpoints.historyReport(historyEntryId), {
      method: "POST",
      body: payload,
    }),
};
