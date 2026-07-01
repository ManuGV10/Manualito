import { ScrollView, View } from "react-native";
import { Button, Text, useTheme } from "react-native-paper";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import { AppLogo } from "@/shared/components/AppLogo";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import type { TranslationKey } from "@/shared/i18n";

type NativeEntryScreenProps = {
  t: (key: TranslationKey) => string;
  onGuest: () => void;
  onLogin: () => void;
  onRegister: () => void;
  guestLoading?: boolean;
  guestError?: string | null;
};

export function NativeEntryScreen({
  t,
  onGuest,
  onLogin,
  onRegister,
  guestLoading = false,
  guestError = null,
}: NativeEntryScreenProps) {
  const theme = useTheme();
  const insets = useSafeAreaInsets();

  return (
    <ScrollView
      contentContainerStyle={{
        minHeight: "100%",
        paddingHorizontal: 20,
        paddingTop: Math.max(insets.top, 24),
        paddingBottom: Math.max(insets.bottom + 24, 28),
        backgroundColor: theme.colors.background,
      }}
    >
      <View style={{ flex: 1, justifyContent: "space-between", gap: 24 }}>
        <View
          style={{
            position: "absolute",
            top: 32,
            right: -42,
            width: 180,
            height: 180,
            borderRadius: 999,
            backgroundColor: theme.dark ? "rgba(123,203,188,0.08)" : "rgba(20,105,94,0.10)",
          }}
        />
        <View
          style={{
            position: "absolute",
            bottom: 180,
            left: -55,
            width: 150,
            height: 150,
            borderRadius: 999,
            backgroundColor: theme.dark ? "rgba(221,181,139,0.06)" : "rgba(216,163,109,0.10)",
          }}
        />

        <View style={{ gap: 26 }}>
          <AppLogo />

          <View style={{ gap: 12 }}>
            <Text variant="displaySmall">{t("landing.mobileEntryTitle")}</Text>
            <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant, lineHeight: 30 }}>
              {t("landing.mobileEntryBody")}
            </Text>
          </View>

          <SurfaceCard style={{ gap: 14 }}>
            <FeatureRow
              icon="file-document-multiple-outline"
              label={t("landing.mobileEntryFeature1")}
            />
            <FeatureRow
              icon="book-open-page-variant-outline"
              label={t("landing.mobileEntryFeature2")}
            />
            <FeatureRow
              icon="message-text-outline"
              label={t("landing.mobileEntryFeature3")}
            />
          </SurfaceCard>
        </View>

        <View style={{ gap: 14 }}>
          <Button mode="contained" onPress={onLogin}>
            {t("landing.login")}
          </Button>
          <Button mode="outlined" onPress={onGuest} loading={guestLoading} disabled={guestLoading}>
            {t("landing.guest")}
          </Button>
          <Button mode="text" onPress={onRegister}>
            {t("landing.register")}
          </Button>

          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant, lineHeight: 20 }}>
            {t("landing.mobileEntryGuestHint")}
          </Text>

          {guestError ? (
            <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
              {guestError}
            </Text>
          ) : null}
        </View>
      </View>
    </ScrollView>
  );
}

function FeatureRow({
  icon,
  label,
}: {
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  label: string;
}) {
  const theme = useTheme();

  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
      <View
        style={{
          width: 42,
          height: 42,
          borderRadius: 14,
          alignItems: "center",
          justifyContent: "center",
          backgroundColor: theme.colors.primaryContainer,
        }}
      >
        <MaterialCommunityIcons
          name={icon}
          size={20}
          color={theme.colors.onPrimaryContainer}
        />
      </View>
      <Text variant="bodyLarge" style={{ flex: 1 }}>
        {label}
      </Text>
    </View>
  );
}
