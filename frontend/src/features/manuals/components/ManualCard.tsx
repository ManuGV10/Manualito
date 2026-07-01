import { useState } from "react";
import { router } from "expo-router";
import { ImageBackground, View, useWindowDimensions } from "react-native";
import { Button, ProgressBar, Text, useTheme } from "react-native-paper";

import type { Manual } from "@/features/manuals/types/manual.types";
import { useI18n } from "@/shared/i18n";
import { StatusBadge } from "@/shared/components/StatusBadge";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { getManualStatusLabel } from "@/features/manuals/utils/manual-status";

type ManualCardProps = {
  manual: Manual;
  sourceContext?: "library" | "explore";
};

export function ManualCard({ manual, sourceContext = "library" }: ManualCardProps) {
  const theme = useTheme();
  const { t } = useI18n();
  const { width } = useWindowDimensions();
  const [imageFailed, setImageFailed] = useState(false);
  const isNarrowViewport = width < 420;
  const overlayBackground =
    theme.dark ? "rgba(0,0,0,0.52)" : "rgba(18, 16, 13, 0.36)";
  const overlayText = theme.dark ? theme.colors.onSurface : "#ffffff";
  const overlaySubtext = theme.dark ? "rgba(242,242,242,0.84)" : "rgba(255,255,255,0.88)";
  const badgeTone =
    manual.status === "READY"
      ? "success"
      : manual.status === "ERROR"
        ? "error"
        : manual.status === "OCR_RUNNING" ||
            manual.status === "PROCESSING" ||
            manual.status === "UPLOADED"
          ? "warning"
          : "info";

  return (
    <SurfaceCard
      padded={false}
      style={{ minWidth: isNarrowViewport ? 0 : 260, overflow: "hidden" }}
    >
      <View style={{ padding: 16, gap: 12 }}>
        <StatusBadge
          label={getManualStatusLabel(t, manual.status, manual.ragStatus)}
          tone={badgeTone}
        />
      </View>
      <View
        style={{
          borderRadius: 18,
          backgroundColor: theme.colors.surfaceVariant,
          minHeight: 188,
          marginHorizontal: 16,
          marginBottom: 12,
          overflow: "hidden",
          justifyContent: "flex-end",
        }}
      >
        {manual.coverUrl && !imageFailed ? (
          <ImageBackground
            source={{ uri: manual.coverUrl }}
            resizeMode="cover"
            onError={() => setImageFailed(true)}
            style={{ minHeight: 188, justifyContent: "flex-end" }}
          >
            <View
              style={{
                padding: 18,
                backgroundColor: overlayBackground,
                gap: 6,
              }}
            >
              <Text variant="titleMedium" style={{ color: overlayText }}>
                {manual.title}
              </Text>
              <Text variant="bodyMedium" style={{ color: overlaySubtext }}>
                {manual.progressLabel}
              </Text>
            </View>
          </ImageBackground>
        ) : (
          <View
            style={{
              minHeight: 188,
              padding: 18,
              justifyContent: "flex-end",
              gap: 4,
            }}
          >
            <Text variant="titleMedium">{manual.title}</Text>
            <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
              {manual.progressLabel}
            </Text>
            {manual.errorMessage ? (
              <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                {manual.errorMessage}
              </Text>
            ) : null}
          </View>
        )}
      </View>

      {manual.progress != null && manual.status !== "READY" ? (
        <View style={{ paddingHorizontal: 16 }}>
          <ProgressBar progress={manual.progress} />
        </View>
      ) : null}

      <View style={{ padding: 16, paddingTop: manual.progress != null && manual.status !== "READY" ? 12 : 4 }}>
        <Button
          mode="contained-tonal"
          buttonColor={theme.colors.elevation.level2}
          onPress={() =>
            router.push({
              pathname: "/(app)/manuals/[manualId]",
              params: {
                manualId: String(manual.id),
                source: sourceContext,
              },
            })
          }
        >
          {t("manualCard.open")}
        </Button>
      </View>
    </SurfaceCard>
  );
}
