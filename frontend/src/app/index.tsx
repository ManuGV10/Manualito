import { Redirect, router } from "expo-router";
import { Platform, ScrollView, View, useWindowDimensions } from "react-native";
import { useMutation } from "@tanstack/react-query";
import { Text, useTheme } from "react-native-paper";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { authApi } from "@/features/auth/api/auth.api";
import {
  LandingProductDemo,
  LandingCategoryMarquee,
  LandingHeader,
  LandingHero,
  LandingHowItWorks,
} from "@/features/landing/components/LandingSections";
import { NativeEntryScreen } from "@/features/landing/components/NativeEntryScreen";
import { LoadingState } from "@/shared/components/LoadingState";
import { useI18n } from "@/shared/i18n";
import { queryClient } from "@/shared/query/client";
import { useSessionStore } from "@/shared/store/session.store";

export default function IndexScreen() {
  const mode = useSessionStore((state) => state.mode);
  const isHydrated = useSessionStore((state) => state.isHydrated);
  const setGuestSession = useSessionStore((state) => state.setGuestSession);
  const theme = useTheme();
  const insets = useSafeAreaInsets();
  const { t } = useI18n();
  const { width } = useWindowDimensions();

  const isWeb = Platform.OS === "web";
  const isDesktop = isWeb && width >= 1120;
  const isTablet = width >= 760 && width < 1120;
  const contentWidth = isDesktop ? 1280 : 1160;
  const continueAsGuestMutation = useMutation({
    mutationFn: authApi.createGuestSession,
    onSuccess: async (result) => {
      await setGuestSession(result.guest_token, result.session);
      queryClient.clear();
      router.replace("/(app)/(tabs)/library");
    },
  });

  const handleContinueAsGuest = () => {
    void continueAsGuestMutation.mutateAsync().catch(() => undefined);
  };

  if (!isHydrated) {
    return <LoadingState label={t("common.loadingSession")} />;
  }

  if (mode) {
    return <Redirect href="/(app)/(tabs)/library" />;
  }

  if (!isWeb) {
    return (
      <NativeEntryScreen
        t={t}
        onGuest={handleContinueAsGuest}
        onLogin={() => router.push("/(auth)/login")}
        onRegister={() => router.push("/(auth)/register")}
        guestLoading={continueAsGuestMutation.isPending}
        guestError={
          continueAsGuestMutation.isError
            ? continueAsGuestMutation.error instanceof Error
              ? continueAsGuestMutation.error.message
              : t("landing.guestError")
            : null
        }
      />
    );
  }

  return (
    <ScrollView
      contentContainerStyle={{
        backgroundColor: theme.colors.background,
        minHeight: "100%",
      }}
    >
      <View
        style={{
          minHeight: "100%",
          paddingTop: isWeb ? 28 : Math.max(insets.top, 18),
          paddingBottom: isWeb ? 46 : Math.max(insets.bottom + 30, 28),
          paddingHorizontal: isWeb ? 28 : 18,
          gap: 34,
        }}
      >
        <View
          style={{
            position: "absolute",
            top: isWeb ? 72 : 26,
            right: isWeb ? 36 : -26,
            width: isWeb ? 300 : 180,
            height: isWeb ? 300 : 180,
            borderRadius: 999,
            backgroundColor: theme.dark ? "rgba(123,203,188,0.07)" : "rgba(20,105,94,0.08)",
          }}
        />
        <View
          style={{
            position: "absolute",
            top: isWeb ? 420 : 500,
            left: isWeb ? -120 : -70,
            width: isWeb ? 260 : 140,
            height: isWeb ? 260 : 140,
            borderRadius: 999,
            backgroundColor: theme.dark ? "rgba(221,181,139,0.05)" : "rgba(216,163,109,0.08)",
          }}
        />

        <View
          style={{
            width: "100%",
            maxWidth: contentWidth,
            alignSelf: "center",
            gap: 30,
          }}
        >
          <LandingHeader
            t={t}
            isDesktop={isDesktop}
            onGuest={handleContinueAsGuest}
            onLogin={() => router.push("/(auth)/login")}
            onRegister={() => router.push("/(auth)/register")}
          />

          <LandingHero
            t={t}
            layout={{ isDesktop, isTablet }}
            actions={{
              onGuest: handleContinueAsGuest,
              onLogin: () => router.push("/(auth)/login"),
              onRegister: () => router.push("/(auth)/register"),
            }}
          />

          <LandingHowItWorks t={t} layout={{ isDesktop, isTablet }} />

          <LandingCategoryMarquee t={t} isDesktop={isDesktop} />

          <LandingProductDemo t={t} layout={{ isDesktop, isTablet }} />

          {continueAsGuestMutation.isError ? (
            <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
              {continueAsGuestMutation.error instanceof Error
                ? continueAsGuestMutation.error.message
                : t("landing.guestError")}
            </Text>
          ) : null}
        </View>
      </View>
    </ScrollView>
  );
}
