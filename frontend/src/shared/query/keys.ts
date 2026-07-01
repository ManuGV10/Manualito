export const queryKeys = {
  repositoryManuals: (search: string) => ["repository", "manuals", search] as const,
  manuals: ["manuals"] as const,
  historyQuestions: (manualId?: number) => ["history", "questions", manualId ?? "all"] as const,
  manualDetail: (manualId: number) => ["manuals", manualId] as const,
  manualPages: (manualId: number) => ["manuals", manualId, "pages"] as const,
  manualSummary: (manualId: number) => ["manuals", manualId, "summary"] as const,
} as const;
