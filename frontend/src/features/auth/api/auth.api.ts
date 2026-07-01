import { endpoints } from "@/shared/api/endpoints";
import { apiRequest } from "@/shared/api/client";
import type {
  AuthTokenResponse,
  AuthUser,
  GuestSession,
  GuestSessionTokenResponse,
  UserPreferencesUpdatePayload,
} from "@/features/auth/types/auth.types";
import { Platform } from "react-native";

type UploadableFile = {
  uri: string;
  name: string;
  type: string;
  file?: File | null;
};

type CredentialsPayload = {
  email: string;
  password: string;
};

export const authApi = {
  register: (payload: CredentialsPayload) =>
    apiRequest<AuthTokenResponse>(endpoints.authRegister, {
      method: "POST",
      body: payload,
    }),
  login: (payload: CredentialsPayload) =>
    apiRequest<AuthTokenResponse>(endpoints.authLogin, {
      method: "POST",
      body: payload,
    }),
  me: () => apiRequest<AuthUser>(endpoints.authMe),
  updatePreferences: (payload: UserPreferencesUpdatePayload) =>
    apiRequest<AuthUser>(endpoints.authPreferences, {
      method: "PATCH",
      body: payload,
    }),
  uploadAvatar: async (file: UploadableFile) => {
    const formData = new FormData();
    await appendUploadableFile(formData, "avatar", file);

    return apiRequest<AuthUser>(endpoints.authAvatar, {
      method: "POST",
      body: formData,
    });
  },
  deleteAvatar: () =>
    apiRequest<AuthUser>(endpoints.authAvatar, {
      method: "DELETE",
    }),
  createGuestSession: () =>
    apiRequest<GuestSessionTokenResponse>(endpoints.guestSessions, {
      method: "POST",
    }),
  getGuestSession: () => apiRequest<GuestSession>(endpoints.guestSessionMe),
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
