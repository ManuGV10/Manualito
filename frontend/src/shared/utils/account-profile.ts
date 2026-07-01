import type { AuthUser } from "@/features/auth/types/auth.types";
import type { AppLanguage } from "@/shared/i18n";
import type { ThemeMode } from "@/shared/store/ui.store";
import { API_URL } from "@/shared/utils/env";

export function resolveAvatarUrl(avatarPath: string | null | undefined) {
  if (!avatarPath) {
    return null;
  }

  return new URL(avatarPath, `${API_URL}/`).toString();
}

export function extractAccountUIState(user: AuthUser): {
  language: AppLanguage;
  themeMode: ThemeMode;
  profileImageUri: string | null;
} {
  return {
    language: normalizeLanguage(user.preferred_language),
    themeMode: normalizeTheme(user.preferred_theme),
    profileImageUri: resolveAvatarUrl(user.avatar_path),
  };
}

function normalizeLanguage(language: string | undefined): AppLanguage {
  return language === "gl" || language === "en" ? language : "es";
}

function normalizeTheme(theme: string | undefined): ThemeMode {
  return theme === "light" || theme === "dark" ? theme : "system";
}
