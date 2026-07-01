import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import { create } from "zustand";

import type { AuthUser, GuestSession, SessionMode } from "@/features/auth/types/auth.types";
import type { ManualAnswerSource } from "@/features/manuals/types/manual.types";
import { useUIStore } from "@/shared/store/ui.store";
import { extractAccountUIState } from "@/shared/utils/account-profile";
import { API_URL } from "@/shared/utils/env";

const SESSION_MODE_KEY = "manualito.session.mode";
const AUTH_TOKEN_KEY = "manualito.auth.token";
const AUTH_USER_KEY = "manualito.auth.user";
const GUEST_TOKEN_KEY = "manualito.guest.token";
const GUEST_SESSION_KEY = "manualito.guest.session";
const GUEST_MANUAL_HISTORY_KEY = "manualito.guest.manual_history";

export type GuestManualHistoryEntry = {
  question: string;
  answer: string;
  insufficientContext: boolean;
  confidence: number;
  sources: ManualAnswerSource[];
  createdAt: string;
};

type SessionState = {
  mode: SessionMode | null;
  authToken: string | null;
  guestToken: string | null;
  user: AuthUser | null;
  guestSession: GuestSession | null;
  guestManualHistory: Record<string, GuestManualHistoryEntry[]>;
  isHydrated: boolean;
  hydrateSession: () => Promise<void>;
  setGuestSession: (token: string, session: GuestSession) => Promise<void>;
  setAuthenticatedSession: (token: string, user: AuthUser) => Promise<void>;
  replaceAuthenticatedUser: (user: AuthUser) => Promise<void>;
  refreshGuestSession: () => Promise<void>;
  appendGuestManualHistoryEntry: (
    manualId: number,
    entry: Omit<GuestManualHistoryEntry, "createdAt">,
  ) => Promise<void>;
  clearSession: () => Promise<void>;
};

export const useSessionStore = create<SessionState>((set) => ({
  mode: null,
  authToken: null,
  guestToken: null,
  user: null,
  guestSession: null,
  guestManualHistory: {},
  isHydrated: false,
  hydrateSession: async () => {
    const [
      mode,
      authToken,
      serializedUser,
      guestToken,
      serializedGuestSession,
      serializedGuestManualHistory,
    ] = await Promise.all([
      getStoredValue(SESSION_MODE_KEY),
      getStoredValue(AUTH_TOKEN_KEY),
      getStoredValue(AUTH_USER_KEY),
      getStoredValue(GUEST_TOKEN_KEY),
      getStoredValue(GUEST_SESSION_KEY),
      getStoredValue(GUEST_MANUAL_HISTORY_KEY),
    ]);

    const parsedMode = mode === "authenticated" || mode === "guest" ? mode : null;
    const authenticatedSessionIsComplete = parsedMode === "authenticated" && Boolean(authToken && serializedUser);
    const guestSessionIsComplete = parsedMode === "guest" && Boolean(guestToken && serializedGuestSession);
    const resolvedMode: SessionMode | null = authenticatedSessionIsComplete
      ? "authenticated"
      : guestSessionIsComplete
        ? "guest"
        : null;

    let validatedMode = resolvedMode;
    let validatedUser =
      resolvedMode === "authenticated" && serializedUser
        ? (JSON.parse(serializedUser) as AuthUser)
        : null;
    let validatedGuestSession =
      resolvedMode === "guest" && serializedGuestSession
        ? (JSON.parse(serializedGuestSession) as GuestSession)
        : null;
    const parsedGuestManualHistory =
      resolvedMode === "guest" && serializedGuestManualHistory
        ? (JSON.parse(serializedGuestManualHistory) as Record<string, GuestManualHistoryEntry[]>)
        : {};

    if (resolvedMode === "authenticated" && authToken) {
      const validation = await validateAuthenticatedSession(authToken);

      if (validation.kind === "invalid") {
        await clearPersistedSession();
        validatedMode = null;
        validatedUser = null;
      } else if (validation.kind === "valid") {
        validatedUser = validation.user;
        syncUIStateFromAuthenticatedUser(validation.user);
      }
    }

    if (resolvedMode === "guest" && guestToken) {
      const validation = await validateGuestSession(guestToken);

      if (validation.kind === "invalid") {
        await clearPersistedSession();
        validatedMode = null;
        validatedGuestSession = null;
      } else if (validation.kind === "valid") {
        validatedGuestSession = validation.session;
      }
    }

    if (validatedMode === "authenticated" && validatedUser) {
      syncUIStateFromAuthenticatedUser(validatedUser);
    }

    set({
      mode: validatedMode,
      authToken: validatedMode === "authenticated" ? authToken : null,
      guestToken: validatedMode === "guest" ? guestToken : null,
      user: validatedMode === "authenticated" ? validatedUser : null,
      guestSession: validatedMode === "guest" ? validatedGuestSession : null,
      guestManualHistory: validatedMode === "guest" ? parsedGuestManualHistory : {},
      isHydrated: true,
    });
  },
  setGuestSession: async (guestToken, guestSession) => {
    await Promise.all([
      setStoredValue(SESSION_MODE_KEY, "guest"),
      setStoredValue(GUEST_TOKEN_KEY, guestToken),
      setStoredValue(GUEST_SESSION_KEY, JSON.stringify(guestSession)),
      setStoredValue(GUEST_MANUAL_HISTORY_KEY, JSON.stringify({})),
      deleteStoredValue(AUTH_TOKEN_KEY),
      deleteStoredValue(AUTH_USER_KEY),
    ]);

    set({
      mode: "guest",
      authToken: null,
      guestToken,
      user: null,
      guestSession,
      guestManualHistory: {},
      isHydrated: true,
    });
    useUIStore.getState().resetNotifications();
  },
  setAuthenticatedSession: async (authToken, user) => {
    await Promise.all([
      setStoredValue(SESSION_MODE_KEY, "authenticated"),
      setStoredValue(AUTH_TOKEN_KEY, authToken),
      setStoredValue(AUTH_USER_KEY, JSON.stringify(user)),
      deleteStoredValue(GUEST_TOKEN_KEY),
      deleteStoredValue(GUEST_SESSION_KEY),
      deleteStoredValue(GUEST_MANUAL_HISTORY_KEY),
    ]);

    set({
      mode: "authenticated",
      authToken,
      guestToken: null,
      user,
      guestSession: null,
      guestManualHistory: {},
      isHydrated: true,
    });
    useUIStore.getState().resetNotifications();
    syncUIStateFromAuthenticatedUser(user);
  },
  replaceAuthenticatedUser: async (user) => {
    await setStoredValue(AUTH_USER_KEY, JSON.stringify(user));

    set((state) => ({
      user: state.mode === "authenticated" ? user : state.user,
    }));
    syncUIStateFromAuthenticatedUser(user);
  },
  refreshGuestSession: async () => {
    const { mode, guestToken } = useSessionStore.getState();
    if (mode !== "guest" || !guestToken) {
      return;
    }

    const validation = await validateGuestSession(guestToken);

    if (validation.kind === "valid") {
      await setStoredValue(GUEST_SESSION_KEY, JSON.stringify(validation.session));
      set((state) => ({
        guestSession: state.mode === "guest" ? validation.session : state.guestSession,
      }));
      return;
    }

    if (validation.kind === "invalid") {
      await useSessionStore.getState().clearSession();
    }
  },
  appendGuestManualHistoryEntry: async (manualId, entry) => {
    const historyKey = String(manualId);
    const createdEntry: GuestManualHistoryEntry = {
      ...entry,
      createdAt: new Date().toISOString(),
    };

    let nextHistory: Record<string, GuestManualHistoryEntry[]> = {};
    set((state) => {
      nextHistory = {
        ...state.guestManualHistory,
        [historyKey]: [...(state.guestManualHistory[historyKey] ?? []), createdEntry],
      };
      return {
        guestManualHistory: nextHistory,
      };
    });

    await setStoredValue(GUEST_MANUAL_HISTORY_KEY, JSON.stringify(nextHistory));
  },
  clearSession: async () => {
    await Promise.all([
      deleteStoredValue(SESSION_MODE_KEY),
      deleteStoredValue(AUTH_TOKEN_KEY),
      deleteStoredValue(AUTH_USER_KEY),
      deleteStoredValue(GUEST_TOKEN_KEY),
      deleteStoredValue(GUEST_SESSION_KEY),
      deleteStoredValue(GUEST_MANUAL_HISTORY_KEY),
    ]);

    set({
      mode: null,
      authToken: null,
      guestToken: null,
      user: null,
      guestSession: null,
      guestManualHistory: {},
      isHydrated: true,
    });
    useUIStore.getState().resetNotifications();
    useUIStore.setState({
      themeMode: "system",
      language: "es",
      profileImageUri: null,
    });
  },
}));

async function validateAuthenticatedSession(
  authToken: string,
): Promise<
  | { kind: "valid"; user: AuthUser }
  | { kind: "invalid" }
  | { kind: "unreachable" }
> {
  try {
    const response = await fetch(buildValidationUrl("/auth/me"), {
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
    });

    if (response.ok) {
      return { kind: "valid", user: (await response.json()) as AuthUser };
    }

    if (response.status === 401) {
      return { kind: "invalid" };
    }

    return { kind: "unreachable" };
  } catch {
    return { kind: "unreachable" };
  }
}

async function validateGuestSession(
  guestToken: string,
): Promise<
  | { kind: "valid"; session: GuestSession }
  | { kind: "invalid" }
  | { kind: "unreachable" }
> {
  try {
    const response = await fetch(buildValidationUrl("/guest-sessions/me"), {
      headers: {
        "X-Guest-Session": guestToken,
      },
    });

    if (response.ok) {
      return { kind: "valid", session: (await response.json()) as GuestSession };
    }

    if (response.status === 401) {
      return { kind: "invalid" };
    }

    return { kind: "unreachable" };
  } catch {
    return { kind: "unreachable" };
  }
}

function buildValidationUrl(path: string) {
  return new URL(path, `${API_URL}/`).toString();
}

async function clearPersistedSession() {
  await Promise.all([
    deleteStoredValue(SESSION_MODE_KEY),
    deleteStoredValue(AUTH_TOKEN_KEY),
    deleteStoredValue(AUTH_USER_KEY),
    deleteStoredValue(GUEST_TOKEN_KEY),
    deleteStoredValue(GUEST_SESSION_KEY),
    deleteStoredValue(GUEST_MANUAL_HISTORY_KEY),
  ]);
}

async function getStoredValue(key: string) {
  if (Platform.OS === "web") {
    return getWebStorage()?.getItem(key) ?? null;
  }

  try {
    return await SecureStore.getItemAsync(key);
  } catch {
    return getWebStorage()?.getItem(key) ?? null;
  }
}

async function setStoredValue(key: string, value: string) {
  if (Platform.OS === "web") {
    getWebStorage()?.setItem(key, value);
    return;
  }

  try {
    await SecureStore.setItemAsync(key, value);
  } catch {
    getWebStorage()?.setItem(key, value);
  }
}

async function deleteStoredValue(key: string) {
  if (Platform.OS === "web") {
    getWebStorage()?.removeItem(key);
    return;
  }

  try {
    await SecureStore.deleteItemAsync(key);
  } catch {
    getWebStorage()?.removeItem(key);
  }
}

function getWebStorage() {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

function syncUIStateFromAuthenticatedUser(user: AuthUser) {
  useUIStore.setState(extractAccountUIState(user));
}
