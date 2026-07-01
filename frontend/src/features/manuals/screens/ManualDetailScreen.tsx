import { useEffect, useState } from "react";
import { Alert, Platform, Pressable, View, useWindowDimensions } from "react-native";
import { useMutation } from "@tanstack/react-query";
import { Button, Divider, Text, TextInput, useTheme } from "react-native-paper";
import { router } from "expo-router";
import { MaterialCommunityIcons } from "@expo/vector-icons";

import { manualsApi } from "@/features/manuals/api/manuals.api";
import { ManualProcessingView } from "@/features/manuals/components/ManualProcessingView";
import { useManual } from "@/features/manuals/hooks/useManual";
import { useManualSummary } from "@/features/manuals/hooks/useManualSummary";
import type { ManualSummary } from "@/features/manuals/types/manual.types";
import { AppShell } from "@/shared/components/AppShell";
import { ErrorState } from "@/shared/components/ErrorState";
import { useI18n } from "@/shared/i18n";
import { LoadingState } from "@/shared/components/LoadingState";
import { queryClient } from "@/shared/query/client";
import { queryKeys } from "@/shared/query/keys";
import { StatusBadge } from "@/shared/components/StatusBadge";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useSessionStore } from "@/shared/store/session.store";
import { useUIStore } from "@/shared/store/ui.store";
import { getManualStatusLabel } from "@/features/manuals/utils/manual-status";
import { getManualVisibilityLabel } from "@/features/manuals/utils/manual-visibility";
import { AudioPlaybackButton } from "@/shared/components/AudioPlaybackButton";

type ManualDetailScreenProps = {
  manualId: number;
  sourceContext?: "library" | "explore";
};

export function ManualDetailScreen({
  manualId,
  sourceContext = "library",
}: ManualDetailScreenProps) {
  const { width } = useWindowDimensions();
  const theme = useTheme();
  const [isEditingTitle, setIsEditingTitle] = useState(false);
  const [draftTitle, setDraftTitle] = useState("");
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({});
  const manualQuery = useManual(manualId);
  const summaryQuery = useManualSummary(manualId, manualQuery.data?.canAskQuestions === true);
  const user = useSessionStore((state) => state.user);
  const mode = useSessionStore((state) => state.mode);
  const enqueueNotification = useUIStore((state) => state.enqueueNotification);
  const { t } = useI18n();
  const [lastObservedStatus, setLastObservedStatus] = useState<string | null>(null);
  const publishMutation = useMutation({
    mutationFn: () => manualsApi.requestPublication(manualId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.manualDetail(manualId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.manuals }),
        queryClient.invalidateQueries({ queryKey: ["repository", "manuals"] }),
      ]);
    },
  });
  const withdrawMutation = useMutation({
    mutationFn: () => manualsApi.requestWithdrawal(manualId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.manualDetail(manualId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.manuals }),
        queryClient.invalidateQueries({ queryKey: ["repository", "manuals"] }),
      ]);
    },
  });
  const processMutation = useMutation({
    mutationFn: () => manualsApi.process(manualId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.manualDetail(manualId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.manuals }),
      ]);
    },
  });
  const renameMutation = useMutation({
    mutationFn: (nextTitle: string) => manualsApi.update(manualId, nextTitle),
    onSuccess: async (updatedManual) => {
      setDraftTitle(updatedManual.title);
      setIsEditingTitle(false);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.manualDetail(manualId) }),
        queryClient.invalidateQueries({ queryKey: queryKeys.manuals }),
        queryClient.invalidateQueries({ queryKey: ["repository", "manuals"] }),
      ]);
    },
  });
  const deleteMutation = useMutation({
    mutationFn: () => manualsApi.delete(manualId),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: queryKeys.manuals }),
        queryClient.invalidateQueries({ queryKey: ["repository", "manuals"] }),
      ]);
      router.replace("/(app)/(tabs)/library");
    },
  });

  useEffect(() => {
    if (manualQuery.data?.title) {
      setDraftTitle(manualQuery.data.title);
    }
  }, [manualQuery.data?.title]);

  useEffect(() => {
    if (!manualQuery.data) {
      return;
    }

    if (lastObservedStatus == null) {
      setLastObservedStatus(manualQuery.data.status);
      return;
    }

    const wasProcessing = new Set(["CREATED", "UPLOADED", "PROCESSING", "OCR_RUNNING", "OCR_COMPLETED"]).has(
      lastObservedStatus as any,
    );

    if (wasProcessing && manualQuery.data.status === "READY") {
      enqueueNotification({
        id: `manual-ready-${manualQuery.data.id}-${manualQuery.data.updatedAt}`,
        manualId: manualQuery.data.id,
        tone: "success",
        message: t("notifications.manualReady", { title: manualQuery.data.title }),
      });
    }

    if (wasProcessing && manualQuery.data.status === "ERROR") {
      enqueueNotification({
        id: `manual-error-${manualQuery.data.id}-${manualQuery.data.updatedAt}`,
        manualId: manualQuery.data.id,
        tone: "error",
        message: t("notifications.manualError", { title: manualQuery.data.title }),
      });
    }

    setLastObservedStatus(manualQuery.data.status);
  }, [enqueueNotification, lastObservedStatus, manualQuery.data, t]);

  if (manualQuery.isLoading) {
    return <LoadingState label={t("detail.loading")} />;
  }

  if (manualQuery.isError || !manualQuery.data) {
    return (
      <ErrorState
        message={
          manualQuery.error instanceof Error
            ? manualQuery.error.message
            : t("detail.error")
        }
        onRetry={() => void manualQuery.refetch()}
      />
    );
  }

  const manual = manualQuery.data;
  const canPublish =
    mode === "authenticated" &&
    user?.id === manual.ownerId &&
    manual.canRequestPublication;
  const canWithdrawFromRepository =
    mode === "authenticated" &&
    user?.id === manual.ownerId &&
    manual.visibility === "PUBLIC";
  const isOwnedByCurrentActor =
    (mode === "authenticated" && user?.id === manual.ownerId) ||
    (mode === "guest" && manual.guestSessionId != null);
  const canDeleteManual =
    mode === "authenticated" &&
    user?.id === manual.ownerId &&
    manual.guestSessionId == null;
  const statusTone =
    manual.status === "READY"
      ? "success"
      : manual.status === "ERROR"
        ? "error"
        : manual.status === "OCR_RUNNING" ||
            manual.status === "PROCESSING" ||
            manual.status === "UPLOADED"
          ? "warning"
          : "info";
  const isProcessingState = manual.status !== "READY";
  const isWideLayout = width >= 1180;
  const navKey = sourceContext === "explore" ? "explore" : "library";
  const parentLabel = sourceContext === "explore" ? t("nav.explore") : t("nav.library");
  const parentHref =
    sourceContext === "explore"
      ? ("/(app)/(tabs)/explore" as const)
      : ("/(app)/(tabs)/library" as const);
  const summaryAudioVersion = summaryQuery.data
    ? JSON.stringify({
        summary: summaryQuery.data.summary,
        objective: summaryQuery.data.objective,
        setup: summaryQuery.data.setup,
        turn_flow: summaryQuery.data.turn_flow,
        scoring_or_win_condition: summaryQuery.data.scoring_or_win_condition,
        important_rules: summaryQuery.data.important_rules,
        ambiguities_or_missing_info: summaryQuery.data.ambiguities_or_missing_info,
      })
    : null;
  const summarySections = summaryQuery.data
    ? buildSummarySections(t, summaryQuery.data)
    : [];

  const handleDeleteManual = () => {
    const message =
      manual.visibility === "PUBLIC"
        ? t("detail.deletePublicBlocked")
        : t("detail.deleteConfirm");

    if (manual.visibility === "PUBLIC") {
      if (Platform.OS === "web") {
        if (typeof window !== "undefined") {
          window.alert(message);
        }
        return;
      }

      Alert.alert(t("detail.delete"), message);
      return;
    }

    if (Platform.OS === "web") {
      if (typeof window === "undefined" || !window.confirm(message)) {
        return;
      }

      void deleteMutation.mutateAsync().catch(() => undefined);
      return;
    }

    Alert.alert(t("detail.delete"), message, [
      { text: t("detail.cancel"), style: "cancel" },
      {
        text: t("detail.delete"),
        style: "destructive",
        onPress: () => {
          void deleteMutation.mutateAsync().catch(() => undefined);
        },
      },
    ]);
  };

  return (
    <AppShell
      navKey={navKey}
      title={isEditingTitle ? t("detail.rename") : manual.title}
      breadcrumbs={[
        { label: parentLabel, href: parentHref },
        { label: manual.title },
      ]}
      headerAccessory={
        <View style={{ gap: 12 }}>
          <View style={{ flexDirection: "row", gap: 10, flexWrap: "wrap" }}>
            <StatusBadge label={getManualVisibilityLabel(t, manual.visibility)} tone="info" />
            {manual.language ? <StatusBadge label={manual.language.toUpperCase()} tone="default" /> : null}
            <StatusBadge
              label={getManualStatusLabel(t, manual.status, manual.ragStatus)}
              tone={statusTone}
            />
            {manual.totalPages ? (
              <StatusBadge
                label={`${manual.totalPages} ${t("detail.pagesTag")}`}
                tone="default"
              />
            ) : null}
          </View>
          {manual.errorMessage && !isProcessingState ? (
            <Text variant="bodySmall" style={{ color: theme.colors.error }}>
              {manual.errorMessage}
            </Text>
          ) : null}
          <View style={{ flexDirection: "row", gap: 12, flexWrap: "wrap" }}>
            {!isProcessingState ? (
              <Button
                mode="contained"
                disabled={!manual.canAskQuestions}
                onPress={() =>
                  router.push({
                    pathname: "/(app)/manuals/[manualId]/chat",
                    params: {
                      manualId: String(manual.id),
                      source: sourceContext,
                    },
                  })
                }
              >
                {t("detail.ask")}
              </Button>
            ) : null}
            {canPublish ? (
              <Button
                mode="contained-tonal"
                onPress={() => {
                  void publishMutation.mutateAsync().catch(() => undefined);
                }}
                loading={publishMutation.isPending}
                disabled={publishMutation.isPending}
              >
                {t("detail.requestPublication")}
              </Button>
            ) : null}
            {canWithdrawFromRepository ? (
              <Button
                mode="contained-tonal"
                onPress={() => {
                  void withdrawMutation.mutateAsync().catch(() => undefined);
                }}
                loading={withdrawMutation.isPending}
                disabled={withdrawMutation.isPending}
              >
                {t("detail.requestWithdrawal")}
              </Button>
            ) : null}
            {isOwnedByCurrentActor ? (
              <Button
                mode="contained-tonal"
                buttonColor={
                  isEditingTitle ? theme.colors.primaryContainer : theme.colors.elevation.level2
                }
                onPress={() => {
                  setDraftTitle(manual.title);
                  setIsEditingTitle((current) => !current);
                }}
              >
                {isEditingTitle ? t("detail.cancel") : t("detail.rename")}
              </Button>
            ) : null}
            {canDeleteManual ? (
              <Button
                mode="contained-tonal"
                buttonColor={theme.colors.errorContainer}
                textColor={theme.colors.onErrorContainer}
                style={{
                  borderWidth: 1,
                  borderColor: theme.colors.error,
                }}
                onPress={handleDeleteManual}
                loading={deleteMutation.isPending}
                disabled={deleteMutation.isPending}
              >
                {t("detail.delete")}
              </Button>
            ) : null}
          </View>
        </View>
      }
    >
      {isProcessingState ? (
        <ManualProcessingView
          manual={manual}
          onRetry={
            manual.status === "ERROR"
              ? () => {
                  void processMutation.mutateAsync().catch(() => undefined);
                }
              : undefined
          }
          isRetrying={processMutation.isPending}
          retryError={
            processMutation.isError
              ? processMutation.error instanceof Error
                ? processMutation.error.message
                : t("detail.processingRetryError")
              : null
          }
        />
      ) : (
        <View style={{ gap: 18 }}>
          <View style={{ gap: 18 }}>
            {isEditingTitle ? (
              <SurfaceCard>
                <View style={{ gap: 14 }}>
                  <Text variant="titleMedium">{t("detail.rename")}</Text>
                  <TextInput
                    mode="outlined"
                    label={t("upload.fieldTitle")}
                    value={draftTitle}
                    onChangeText={setDraftTitle}
                  />
                  <View style={{ flexDirection: "row", gap: 10, flexWrap: "wrap" }}>
                    <Button
                      mode="contained"
                      onPress={() => {
                        void renameMutation.mutateAsync(draftTitle.trim()).catch(() => undefined);
                      }}
                      loading={renameMutation.isPending}
                      disabled={draftTitle.trim().length === 0 || renameMutation.isPending}
                    >
                      {t("detail.save")}
                    </Button>
                    <Button
                      mode="text"
                      onPress={() => {
                        setDraftTitle(manual.title);
                        setIsEditingTitle(false);
                      }}
                    >
                      {t("detail.cancel")}
                    </Button>
                  </View>
                  {renameMutation.isError ? (
                    <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                      {renameMutation.error instanceof Error
                        ? renameMutation.error.message
                        : t("detail.renameError")}
                    </Text>
                  ) : null}
                </View>
              </SurfaceCard>
            ) : null}

            <SurfaceCard>
              <View style={{ flexDirection: "row", justifyContent: "space-between", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
                <Text variant="titleMedium">{t("detail.quickSummary")}</Text>
                {manual.canAskQuestions && summaryQuery.data ? (
                  <AudioPlaybackButton
                    playbackKey={`summary-${manual.id}`}
                    label={t("tts.playSummary")}
                    fetchAudio={() => manualsApi.summaryAudio(manual.id)}
                    sourceVersion={summaryAudioVersion}
                  />
                ) : null}
              </View>
              {!manual.canAskQuestions ? (
                <Text variant="bodyMedium">{t("detail.summaryPending")}</Text>
              ) : summaryQuery.isLoading ? (
                <LoadingState label="Generando resumen..." />
              ) : summaryQuery.isError ? (
                <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                  {summaryQuery.error instanceof Error
                    ? summaryQuery.error.message
                    : t("detail.summaryError")}
                </Text>
              ) : summaryQuery.data ? (
                <>
                  <Text variant="bodyLarge">{summaryQuery.data.summary}</Text>
                  {summarySections.length ? (
                    <>
                      <Divider />
                      <View style={{ gap: 10 }}>
                        {summarySections.map((section) => (
                          <View
                            key={section.key}
                            style={{
                              borderRadius: 22,
                              overflow: "hidden",
                              borderWidth: 1,
                              borderColor: theme.colors.outlineVariant,
                              backgroundColor: theme.colors.elevation.level1,
                            }}
                          >
                            <Pressable
                              onPress={() =>
                                setExpandedSections((current) => ({
                                  ...current,
                                  [section.key]: !(current[section.key] ?? false),
                                }))
                              }
                            >
                              <View
                                style={{
                                  paddingHorizontal: 18,
                                  paddingVertical: 16,
                                  backgroundColor: theme.colors.elevation.level2,
                                  flexDirection: "row",
                                  alignItems: "center",
                                  justifyContent: "space-between",
                                  gap: 12,
                                }}
                              >
                                <Text
                                  variant="titleSmall"
                                  style={{
                                    fontWeight: "700",
                                    color: theme.colors.primary,
                                    flexShrink: 1,
                                  }}
                                >
                                  {section.title}
                                </Text>
                                <MaterialCommunityIcons
                                  name={
                                    expandedSections[section.key] ?? false
                                      ? "chevron-up"
                                      : "chevron-down"
                                  }
                                  size={20}
                                  color={theme.colors.onSurfaceVariant}
                                />
                              </View>
                            </Pressable>

                            {expandedSections[section.key] ?? false ? (
                              <View
                              style={{
                                  paddingHorizontal: 18,
                                  paddingVertical: 18,
                                  gap: 10,
                                  backgroundColor: theme.colors.elevation.level1,
                                  borderTopWidth: 1,
                                  borderTopColor: theme.colors.outlineVariant,
                                }}
                              >
                                {section.kind === "text" ? (
                                  <Text
                                    variant="bodyMedium"
                                    style={{ color: theme.colors.onSurface }}
                                  >
                                    {section.content}
                                  </Text>
                                ) : (
                                  section.items.map((item, index) => (
                                    <Text
                                      key={`${section.key}-${index}-${item}`}
                                      variant="bodyMedium"
                                      style={{ color: theme.colors.onSurface }}
                                    >
                                      - {item}
                                    </Text>
                                  ))
                                )}
                              </View>
                            ) : null}
                          </View>
                        ))}
                      </View>
                    </>
                  ) : null}
                </>
              ) : null}
            </SurfaceCard>
            {publishMutation.isError ? (
              <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                {publishMutation.error instanceof Error
                  ? publishMutation.error.message
                  : t("detail.publishError")}
              </Text>
            ) : null}
            {withdrawMutation.isError ? (
              <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                {withdrawMutation.error instanceof Error
                  ? withdrawMutation.error.message
                  : t("detail.withdrawError")}
              </Text>
            ) : null}
            {deleteMutation.isError ? (
              <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                {deleteMutation.error instanceof Error
                  ? deleteMutation.error.message
                  : t("detail.deleteError")}
              </Text>
            ) : null}
          </View>
        </View>
      )}
    </AppShell>
  );
}

type SummarySection =
  | {
      key: string;
      title: string;
      kind: "text";
      content: string;
    }
  | {
      key: string;
      title: string;
      kind: "list";
      items: string[];
    };

function buildSummarySections(
  t: (key: any, params?: any) => string,
  summary: ManualSummary,
): SummarySection[] {
  const sections: SummarySection[] = [];

  if (summary.objective?.trim()) {
    sections.push({
      key: "objective",
      title: t("detail.summaryObjective"),
      kind: "text",
      content: normalizeSummaryDisplayText(summary.objective, { preserveLineBreaks: true }),
    });
  }

  if (summary.setup?.trim()) {
    sections.push({
      key: "setup",
      title: t("detail.summarySetup"),
      kind: "text",
      content: normalizeSummaryDisplayText(summary.setup, { preserveLineBreaks: true }),
    });
  }

  if (summary.turn_flow?.trim()) {
    sections.push({
      key: "turnFlow",
      title: t("detail.summaryTurnFlow"),
      kind: "text",
      content: normalizeSummaryDisplayText(summary.turn_flow, { preserveLineBreaks: true }),
    });
  }

  if (summary.scoring_or_win_condition?.trim()) {
    sections.push({
      key: "scoring",
      title: t("detail.summaryScoring"),
      kind: "text",
      content: normalizeSummaryDisplayText(summary.scoring_or_win_condition, {
        preserveLineBreaks: true,
      }),
    });
  }

  if (summary.important_rules.length) {
    sections.push({
      key: "importantRules",
      title: t("detail.importantRules"),
      kind: "list",
      items: summary.important_rules
        .map((rule) => normalizeSummaryDisplayText(rule))
        .filter((rule) => rule.length > 0),
    });
  }

  if (summary.ambiguities_or_missing_info.length) {
    sections.push({
      key: "ambiguities",
      title: t("detail.summaryAmbiguities"),
      kind: "list",
      items: summary.ambiguities_or_missing_info
        .map((item) => normalizeSummaryDisplayText(item))
        .filter((item) => item.length > 0),
    });
  }

  return sections.filter((section) =>
    section.kind === "text" ? section.content.length > 0 : section.items.length > 0,
  );
}

function normalizeSummaryDisplayText(
  value: string | null | undefined,
  options: { preserveLineBreaks?: boolean } = {},
): string {
  const base = (value ?? "")
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/__(.*?)__/g, "$1")
    .replace(/^\s*[-*]\s*/gm, "")
    .trim();

  if (!options.preserveLineBreaks) {
    return base.replace(/\s+/g, " ").trim();
  }

  const normalizedLines = base
    .split(/\r?\n/)
    .map((line) => line.replace(/[ \t]+/g, " ").trim())
    .filter((line) => line.length > 0);

  const joined = normalizedLines.join("\n");

  return joined
    .replace(/(?<=\.)\s+(?=\d+\.\s)/g, "\n")
    .replace(/(?<=\.)\s+(?=\*\s)/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}
