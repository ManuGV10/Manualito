export type AuthUser = {
  id: number;
  email: string;
  is_active: boolean;
  preferred_language: "es" | "gl" | "en";
  preferred_theme: "light" | "dark" | "system";
  avatar_path: string | null;
  created_at: string;
};

export type AuthTokenResponse = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export type GuestSession = {
  id: number;
  expires_at: string;
  created_at: string;
  last_seen_at: string;
  manuals_created_count: number;
  questions_asked_count: number;
  is_active: boolean;
};

export type GuestSessionTokenResponse = {
  guest_token: string;
  token_type: "guest";
  session: GuestSession;
};

export type SessionMode = "guest" | "authenticated";

export type UserPreferencesUpdatePayload = {
  preferred_language?: "es" | "gl" | "en";
  preferred_theme?: "light" | "dark" | "system";
};
