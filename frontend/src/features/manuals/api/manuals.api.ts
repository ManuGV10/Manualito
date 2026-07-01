import { Platform } from "react-native";

import { endpoints } from "@/shared/api/endpoints";
import { apiRequest } from "@/shared/api/client";
import type {
  ManualAnswer,
  ManualApi,
  ManualAudio,
  ManualPage,
  ManualSummary,
} from "@/features/manuals/types/manual.types";

type UploadableFile = {
  uri: string;
  name: string;
  type: string;
  file?: File | null;
};

export const manualsApi = {
  list: () => apiRequest<ManualApi[]>(endpoints.manuals),
  listPublic: (q?: string) =>
    apiRequest<ManualApi[]>(endpoints.repositoryManuals, {
      query: { q },
    }),
  detail: (manualId: number | string) => apiRequest<ManualApi>(endpoints.manualById(manualId)),
  delete: (manualId: number | string) =>
    apiRequest<void>(endpoints.manualById(manualId), {
      method: "DELETE",
    }),
  create: (title: string) =>
    apiRequest<ManualApi>(endpoints.manuals, {
      method: "POST",
      body: { title },
    }),
  update: (manualId: number | string, title: string) =>
    apiRequest<ManualApi>(endpoints.manualById(manualId), {
      method: "PUT",
      body: { title },
    }),
  updateVisibility: (manualId: number | string, visibility: "PRIVATE" | "PUBLIC") =>
    apiRequest<ManualApi>(endpoints.manualVisibility(manualId), {
      method: "PATCH",
      body: { visibility },
    }),
  requestPublication: (manualId: number | string) =>
    apiRequest<ManualApi>(endpoints.manualPublishRequest(manualId), {
      method: "POST",
    }),
  requestWithdrawal: (manualId: number | string) =>
    apiRequest<ManualApi>(endpoints.manualWithdrawRequest(manualId), {
      method: "POST",
    }),
  process: (manualId: number | string) =>
    apiRequest<ManualApi>(endpoints.manualProcess(manualId), {
      method: "POST",
    }),
  pages: (manualId: number | string) =>
    apiRequest<ManualPage[]>(endpoints.manualPages(manualId)),
  summary: (manualId: number | string) =>
    apiRequest<ManualSummary>(endpoints.manualSummary(manualId), {
      method: "POST",
    }),
  askQuestion: (manualId: number | string, question: string) =>
    apiRequest<ManualAnswer>(endpoints.manualQuestion(manualId), {
      method: "POST",
      body: { question },
    }),
  summaryAudio: (manualId: number | string) =>
    apiRequest<ManualAudio>(endpoints.manualTtsSummary(manualId), {
      method: "POST",
    }),
  answerAudio: (manualId: number | string, answerText: string) =>
    apiRequest<ManualAudio>(endpoints.manualTtsAnswer(manualId), {
      method: "POST",
      body: { answer_text: answerText },
    }),
  uploadPdf: async (manualId: number | string, file: UploadableFile) => {
    const formData = new FormData();

    await appendUploadableFile(formData, "pdf", file);

    return apiRequest<ManualApi>(endpoints.manualPdfUpload(manualId), {
      method: "POST",
      body: formData,
    });
  },
  uploadImages: async (
    manualId: number | string,
    files: UploadableFile[],
  ) => {
    const formData = new FormData();

    for (const file of files) {
      await appendUploadableFile(formData, "images", file);
    }

    return apiRequest<ManualApi>(endpoints.manualImagesUpload(manualId), {
      method: "POST",
      body: formData,
    });
  },
};

async function appendUploadableFile(
  formData: FormData,
  fieldName: string,
  file: UploadableFile,
) {
  if (Platform.OS === "web") {
    const webFile = await resolveWebFile(file);
    formData.append(fieldName, webFile, file.name);
    return;
  }

  formData.append(fieldName, {
    uri: file.uri,
    name: file.name,
    type: file.type,
  } as never);
}

async function resolveWebFile(file: UploadableFile) {
  if (file.file instanceof File) {
    return file.file;
  }

  const response = await fetch(file.uri);
  const blob = await response.blob();

  return new File([blob], file.name, {
    type: file.type || blob.type || "application/octet-stream",
  });
}
