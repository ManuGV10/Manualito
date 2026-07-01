import { Image, useWindowDimensions, View } from "react-native";
import { router } from "expo-router";
import * as ImagePicker from "expo-image-picker";
import { useMutation } from "@tanstack/react-query";
import { Button, SegmentedButtons, Text, useTheme } from "react-native-paper";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import { authApi } from "@/features/auth/api/auth.api";
import { useManuals } from "@/features/manuals/hooks/useManuals";
import { AppShell } from "@/shared/components/AppShell";
import { GUEST_LIMITS } from "@/shared/constants/guest-limits";
import { useI18n } from "@/shared/i18n";
import { queryClient } from "@/shared/query/client";
import { StatusBadge } from "@/shared/components/StatusBadge";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useSessionStore } from "@/shared/store/session.store";
import { useUIStore } from "@/shared/store/ui.store";
import { brandTokens } from "@/shared/theme";

export function SettingsScreen() {
  const { width } = useWindowDimensions();
  const {
    themeMode,
    setThemeMode,
    language,
    setLanguage,
    profileImageUri,
    setProfileImageUri,
  } = useUIStore();
  const clearSession = useSessionStore((state) => state.clearSession);
  const replaceAuthenticatedUser = useSessionStore((state) => state.replaceAuthenticatedUser);
  const mode = useSessionStore((state) => state.mode);
  const user = useSessionStore((state) => state.user);
  const guestSession = useSessionStore((state) => state.guestSession);
  const manualsQuery = useManuals();
  const theme = useTheme();
  const { t } = useI18n();
  const isCompactLayout = width < 960;
  const segmentedBaseStyle = {
    borderColor: theme.colors.outline,
    backgroundColor: theme.colors.elevation.level1,
  } as const;
  const segmentedActiveStyle = {
    backgroundColor: theme.colors.primaryContainer,
    borderColor: theme.colors.primary,
  } as const;
  const isAuthenticated = mode === "authenticated";
  const preferencesSectionGap = isCompactLayout ? 22 : isAuthenticated ? 28 : 32;
  const preferencesSectionPaddingTop = isCompactLayout ? 6 : isAuthenticated ? 10 : 18;
  const preferencesSectionPaddingBottom = isCompactLayout ? 0 : isAuthenticated ? 2 : 10;
  const preferencesSectionJustify = isCompactLayout
    ? "flex-start"
    : isAuthenticated
      ? "space-evenly"
      : "center";

  const preferencesMutation = useMutation({
    mutationFn: authApi.updatePreferences,
    onSuccess: async (updatedUser) => {
      await replaceAuthenticatedUser(updatedUser);
    },
  });

  const avatarMutation = useMutation({
    mutationFn: authApi.uploadAvatar,
    onSuccess: async (updatedUser) => {
      await replaceAuthenticatedUser(updatedUser);
    },
  });

  const manualCount =
    mode === "authenticated"
      ? manualsQuery.data?.length ?? 0
      : guestSession?.manuals_created_count ?? 0;
  const guestQuestionCount = guestSession?.questions_asked_count ?? 0;
  const publicContributionCount =
    mode === "authenticated"
      ? manualsQuery.data?.filter((manual) => manual.visibility === "PUBLIC").length ?? 0
      : 0;

  const handleSelectProfileImage = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) {
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      allowsMultipleSelection: false,
      quality: 1,
      selectionLimit: 1,
    });

    if (result.canceled || !result.assets?.length) {
      return;
    }

    const selectedAsset = result.assets[0];
    const previousProfileImageUri = profileImageUri;

    setProfileImageUri(selectedAsset.uri);

    if (!isAuthenticated) {
      return;
    }

    try {
      await avatarMutation.mutateAsync({
        uri: selectedAsset.uri,
        name: selectedAsset.fileName ?? "avatar.jpg",
        type: selectedAsset.mimeType ?? "image/jpeg",
        file: "file" in selectedAsset ? selectedAsset.file ?? null : null,
      });
    } catch {
      setProfileImageUri(previousProfileImageUri);
    }
  };

  const handleLanguageChange = (nextLanguage: "es" | "gl" | "en") => {
    const previousLanguage = language;
    setLanguage(nextLanguage);

    if (!isAuthenticated) {
      return;
    }

    void preferencesMutation
      .mutateAsync({ preferred_language: nextLanguage })
      .catch(() => setLanguage(previousLanguage));
  };

  const handleThemeChange = (nextTheme: "light" | "dark" | "system") => {
    const previousTheme = themeMode;
    setThemeMode(nextTheme);

    if (!isAuthenticated) {
      return;
    }

    void preferencesMutation
      .mutateAsync({ preferred_theme: nextTheme })
      .catch(() => setThemeMode(previousTheme));
  };

  return (
    <AppShell navKey="settings" title={t("settings.title")} subtitle={t("settings.subtitle")}>
      <View style={{ gap: 20 }}>
        <SurfaceCard style={{ padding: 28 }}>
          <View
            style={{
              flexDirection: isCompactLayout ? "column" : "row",
              alignItems: isCompactLayout ? "flex-start" : "center",
              justifyContent: "space-between",
              gap: 24,
              flexWrap: "wrap",
            }}
          >
            <View
              style={{
                flexDirection: isCompactLayout ? "column" : "row",
                alignItems: isCompactLayout ? "flex-start" : "center",
                gap: 20,
                flex: 1,
                width: "100%",
              }}
            >
              <View
                style={{
                  width: 118,
                  height: 118,
                  borderRadius: 59,
                  alignItems: "center",
                  justifyContent: "center",
                  overflow: "hidden",
                  backgroundColor:
                    mode === "authenticated" ? theme.colors.secondaryContainer : theme.colors.surfaceVariant,
                }}
              >
                {profileImageUri ? (
                  <Image source={{ uri: profileImageUri }} style={{ width: 118, height: 118 }} />
                ) : (
                  <MaterialCommunityIcons
                    name={mode === "authenticated" ? "account-circle-outline" : "account-outline"}
                    size={62}
                    color={mode === "authenticated" ? theme.colors.primary : theme.colors.onSurfaceVariant}
                  />
                )}
              </View>

              <View style={{ gap: 10, flex: 1, width: "100%" }}>
                <StatusBadge
                  label={
                    mode === "authenticated"
                      ? t("settings.profileCardRegistered")
                      : t("settings.profileCardGuest")
                  }
                  tone={mode === "authenticated" ? "warning" : "info"}
                />
                <Text variant="headlineMedium">
                  {mode === "authenticated" ? user?.email ?? t("settings.registeredUser") : t("settings.guestSession")}
                </Text>
                <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
                  {mode === "authenticated"
                    ? user?.email ?? ""
                    : t("settings.guestDescription", {
                        manuals: guestSession?.manuals_created_count ?? 0,
                        questions: guestSession?.questions_asked_count ?? 0,
                      })}
                </Text>
                {isAuthenticated ? (
                  <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 10 }}>
                    <Button
                      mode="outlined"
                      icon="camera-outline"
                      compact
                      onPress={() => {
                        void handleSelectProfileImage();
                      }}
                      loading={avatarMutation.isPending}
                      disabled={avatarMutation.isPending}
                    >
                      {t("settings.changeProfilePhoto")}
                    </Button>
                  </View>
                ) : null}
              </View>
            </View>

            <View
              style={{
                flexDirection: "row",
                gap: 14,
                flexWrap: "wrap",
                width: "100%",
              }}
            >
              {mode === "authenticated" ? (
                <MetricCard label={t("settings.manualsUploaded")} value={String(manualCount)} />
              ) : null}
              {mode === "authenticated" ? (
                <MetricCard
                  label={t("settings.manualsPublished")}
                  value={String(publicContributionCount)}
                />
              ) : null}
              {mode === "guest" ? (
                <>
                  <MetricCard
                    label={t("settings.guestManualBalance")}
                    value={t("settings.guestUsageValue", {
                      used: manualCount,
                      limit: GUEST_LIMITS.manuals,
                    })}
                    compact
                    warning={manualCount >= GUEST_LIMITS.manuals}
                  />
                  <MetricCard
                    label={t("settings.guestQuestionBalance")}
                    value={t("settings.guestUsageValue", {
                      used: guestQuestionCount,
                      limit: GUEST_LIMITS.questions,
                    })}
                    compact
                    warning={guestQuestionCount >= GUEST_LIMITS.questions}
                  />
                </>
              ) : null}
            </View>
          </View>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant, marginTop: 12 }}>
            {mode === "guest"
              ? t("settings.guestLimitHint", {
                  manuals: GUEST_LIMITS.manuals,
                  questions: GUEST_LIMITS.questions,
                })
              : t("settings.profilePhotoHint")}
          </Text>
        </SurfaceCard>

        <View
          style={{
            flexDirection: isCompactLayout ? "column" : "row",
            alignItems: "stretch",
            gap: 20,
          }}
        >
          <View style={{ flex: 0.95, gap: 20 }}>
            <SurfaceCard
              style={{
                flex: isCompactLayout ? 0 : 1,
                justifyContent: isCompactLayout ? "flex-start" : "space-between",
              }}
            >
              <Text variant="titleLarge">{t("settings.appPreferences")}</Text>
              <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
                {mode === "authenticated"
                  ? t("settings.preferencesBodyAuthenticated")
                  : t("settings.preferencesBodyGuest")}
              </Text>
              <View
                style={{
                  gap: preferencesSectionGap,
                  flex: isCompactLayout ? 0 : 1,
                  justifyContent: preferencesSectionJustify,
                  paddingTop: preferencesSectionPaddingTop,
                  paddingBottom: preferencesSectionPaddingBottom,
                }}
              >
                <View style={{ gap: 10 }}>
                  <Text variant="labelMedium">{t("settings.language")}</Text>
                  <SegmentedButtons
                    value={language}
                    onValueChange={(value) => handleLanguageChange(value as "es" | "gl" | "en")}
                    buttons={[
                      {
                        value: "es",
                        label: "ES",
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: language === "es" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                      {
                        value: "gl",
                        label: "GL",
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: language === "gl" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                      {
                        value: "en",
                        label: "EN",
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: language === "en" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                    ]}
                  />
                </View>
                <View style={{ gap: 10 }}>
                  <Text variant="labelMedium">{t("settings.theme")}</Text>
                  <SegmentedButtons
                    value={themeMode}
                    onValueChange={(value) =>
                      handleThemeChange(value as "light" | "dark" | "system")
                    }
                    buttons={[
                      {
                        value: "light",
                        label: t("settings.light"),
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: themeMode === "light" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                      {
                        value: "dark",
                        label: t("settings.dark"),
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: themeMode === "dark" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                      {
                        value: "system",
                        label: t("settings.system"),
                        checkedColor: theme.colors.onPrimaryContainer,
                        uncheckedColor: theme.colors.onSurfaceVariant,
                        style: themeMode === "system" ? segmentedActiveStyle : segmentedBaseStyle,
                      },
                    ]}
                  />
                </View>
              </View>
            </SurfaceCard>
          </View>

          <View style={{ flex: 1.05, gap: 20 }}>
            <SurfaceCard
              style={{
                backgroundColor: theme.dark
                  ? theme.colors.primaryContainer
                  : theme.colors.surface,
                borderWidth: 1,
                borderColor: theme.dark ? theme.colors.primary : theme.colors.outline,
              }}
            >
              <View
                style={{
                  flexDirection: isCompactLayout ? "column" : "row",
                  alignItems: "flex-start",
                  gap: 14,
                }}
              >
                <View
                  style={{
                    width: 52,
                    height: 52,
                    borderRadius: 18,
                    alignItems: "center",
                    justifyContent: "center",
                    backgroundColor: theme.dark
                      ? theme.colors.primary
                      : theme.colors.primaryContainer,
                  }}
                >
                  <MaterialCommunityIcons
                    name={mode === "authenticated" ? "star-four-points-outline" : "compass-outline"}
                    size={24}
                    color={theme.dark ? theme.colors.onPrimary : theme.colors.onPrimaryContainer}
                  />
                </View>

                <View style={{ flex: 1, gap: 8 }}>
                  <Text
                    variant="labelMedium"
                    style={{
                      color: theme.colors.primary,
                      letterSpacing: 0.4,
                      textTransform: "uppercase",
                    }}
                  >
                    {mode === "authenticated" ? "Cuenta" : "Modo temporal"}
                  </Text>
                  <Text
                    variant="headlineSmall"
                    style={{ color: theme.dark ? theme.colors.onPrimaryContainer : theme.colors.onSurface }}
                  >
                    {mode === "authenticated" ? t("settings.proArchivist") : t("settings.guestExplorer")}
                  </Text>
                  <Text
                    variant="bodyLarge"
                    style={{
                      color: theme.dark
                        ? theme.colors.onPrimaryContainer
                        : theme.colors.onSurfaceVariant,
                    }}
                  >
                    {mode === "authenticated" ? t("settings.proBody") : t("settings.guestBody")}
                  </Text>
                </View>
              </View>
            </SurfaceCard>

            <SurfaceCard
              tone="muted"
              style={{
                backgroundColor: theme.dark
                  ? theme.colors.surfaceVariant
                  : theme.colors.elevation.level1,
              }}
            >
              <Text variant="titleLarge">{t("settings.account")}</Text>
              <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
                {mode === "authenticated"
                  ? t("settings.accountBodyAuthenticated")
                  : t("settings.accountBodyGuest")}
              </Text>
              <Button
                mode="contained-tonal"
                onPress={async () => {
                  await clearSession();
                  queryClient.clear();
                  router.replace("/");
                }}
              >
                {mode === "authenticated" ? t("settings.logout") : t("settings.exitGuest")}
              </Button>
              {preferencesMutation.isError ? (
                <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                  {preferencesMutation.error instanceof Error
                    ? preferencesMutation.error.message
                    : t("settings.preferencesError")}
                </Text>
              ) : null}
              {avatarMutation.isError ? (
                <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                  {avatarMutation.error instanceof Error
                    ? avatarMutation.error.message
                    : t("settings.avatarError")}
                </Text>
              ) : null}
            </SurfaceCard>
          </View>
        </View>
      </View>
    </AppShell>
  );
}

function MetricCard({
  label,
  value,
  compact = false,
  warning = false,
}: {
  label: string;
  value: string;
  compact?: boolean;
  warning?: boolean;
}) {
  const theme = useTheme();

  return (
    <View
      style={{
        minWidth: compact ? 180 : 132,
        paddingHorizontal: 18,
        paddingVertical: 16,
        borderRadius: 18,
        backgroundColor: theme.colors.elevation.level1,
        borderWidth: 1,
        borderColor: theme.colors.outlineVariant,
        gap: 6,
      }}
    >
      <Text variant="labelSmall" style={{ color: theme.colors.onSurfaceVariant }}>
        {label}
      </Text>
      <Text
        variant={compact ? "titleMedium" : "headlineSmall"}
        style={{
          color: warning
            ? brandTokens.colors.warning
            : compact
              ? theme.colors.primary
              : theme.colors.primary,
        }}
      >
        {value}
      </Text>
    </View>
  );
}
