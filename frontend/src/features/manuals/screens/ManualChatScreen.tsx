import { useMemo, useState, type ReactNode } from "react";
import { Pressable, ScrollView, View } from "react-native";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import { Button, Text, TextInput, useTheme } from "react-native-paper";

import { useHistoryQuestions } from "@/features/history/hooks/useHistoryQuestions";
import { useReportAnswer } from "@/features/history/hooks/useReportAnswer";
import { manualsApi } from "@/features/manuals/api/manuals.api";
import type { HistoryQuestion, ReportReason } from "@/features/history/types/history.types";
import { useManual } from "@/features/manuals/hooks/useManual";
import { useAskManualQuestion } from "@/features/manuals/hooks/useAskManualQuestion";
import type { ManualAnswerSource } from "@/features/manuals/types/manual.types";
import { AppShell } from "@/shared/components/AppShell";
import { AudioPlaybackButton } from "@/shared/components/AudioPlaybackButton";
import { ErrorState } from "@/shared/components/ErrorState";
import { LoadingState } from "@/shared/components/LoadingState";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useI18n } from "@/shared/i18n";
import { useSessionStore } from "@/shared/store/session.store";
import { brandTokens } from "@/shared/theme";

type ManualChatScreenProps = {
  manualId: number;
  sourceContext?: "library" | "explore";
};

type SessionEntry = {
  question: string;
  answer: string;
  insufficientContext: boolean;
  confidence: number;
  sources: ManualAnswerSource[];
  historyEntryId: number | null;
};

const EMPTY_GUEST_HISTORY_ENTRIES: ReadonlyArray<
  ReturnType<typeof useSessionStore.getState>["guestManualHistory"][string][number]
> = [];

export function ManualChatScreen({
  manualId,
  sourceContext = "library",
}: ManualChatScreenProps) {
  const [question, setQuestion] = useState("");
  const [expandedEntryId, setExpandedEntryId] = useState<number | null>(null);
  const [sessionEntries, setSessionEntries] = useState<SessionEntry[]>([]);
  const guestHistoryEntries = useSessionStore((state) => state.guestManualHistory[String(manualId)]);
  const appendGuestManualHistoryEntry = useSessionStore((state) => state.appendGuestManualHistoryEntry);
  const refreshGuestSession = useSessionStore((state) => state.refreshGuestSession);
  const askQuestion = useAskManualQuestion(manualId);
  const manualQuery = useManual(manualId);
  const mode = useSessionStore((state) => state.mode);
  const isAuthenticated = mode === "authenticated";
  const historyQuery = useHistoryQuestions(isAuthenticated, manualId);
  const { t } = useI18n();
  const theme = useTheme();
  const manualTitle = manualQuery.data?.title ?? `Manual #${manualId}`;

  const sortedHistory = useMemo(
    () =>
      [...(historyQuery.data ?? [])].sort(
        (left, right) =>
          new Date(right.created_at).getTime() - new Date(left.created_at).getTime(),
      ),
    [historyQuery.data],
  );
  const sortedGuestHistory = useMemo(
    () =>
      (guestHistoryEntries ?? EMPTY_GUEST_HISTORY_ENTRIES)
        .map((entry, index) => mapGuestHistoryEntryToHistoryQuestion(entry, index, manualId, manualTitle))
        .sort(
          (left, right) =>
            new Date(right.created_at).getTime() - new Date(left.created_at).getTime(),
        ),
    [guestHistoryEntries, manualId, manualTitle],
  );

  const canSubmit = question.trim().length >= 2 && !askQuestion.isPending;
  const hasActiveConversation = sessionEntries.length > 0;
  const navKey = sourceContext === "explore" ? "explore" : "library";
  const parentLabel = sourceContext === "explore" ? t("nav.explore") : t("nav.library");
  const parentHref =
    sourceContext === "explore"
      ? ("/(app)/(tabs)/explore" as const)
      : ("/(app)/(tabs)/library" as const);

  const handleAskQuestion = async () => {
    try {
      const askedQuestion = question.trim();
      const result = await askQuestion.mutateAsync(askedQuestion);
      setQuestion("");
      setSessionEntries((current) => [
        ...current,
        {
          question: askedQuestion,
          answer: result.answer,
          insufficientContext: result.insufficient_context,
          confidence: result.confidence,
          sources: result.sources,
          historyEntryId: result.history_entry_id,
        },
      ]);
      if (!isAuthenticated) {
        await appendGuestManualHistoryEntry(manualId, {
          question: askedQuestion,
          answer: result.answer,
          insufficientContext: result.insufficient_context,
          confidence: result.confidence,
          sources: result.sources,
        });
        await refreshGuestSession();
      }
    } catch {
      if (!isAuthenticated) {
        await refreshGuestSession();
      }
      // El estado de error ya queda reflejado en la mutación.
    }
  };

  if (manualQuery.isError) {
    return (
      <ErrorState
        message={manualQuery.error instanceof Error ? manualQuery.error.message : t("detail.error")}
        onRetry={() => void manualQuery.refetch()}
      />
    );
  }

  return (
    <AppShell
      navKey={navKey}
      title={t("chat.title")}
      subtitle={hasActiveConversation ? manualTitle : t("chat.askAnother")}
      breadcrumbs={[
        { label: parentLabel, href: parentHref },
        {
          label: manualTitle,
          href: {
            pathname: "/(app)/manuals/[manualId]",
            params: { manualId: String(manualId), source: sourceContext },
          },
        },
        { label: t("chat.title") },
      ]}
      scroll={!hasActiveConversation}
    >
      {hasActiveConversation ? (
        <View style={{ flex: 1, gap: 18 }}>
          {askQuestion.isError ? (
            <SurfaceCard tone="error">
              <Text variant="bodyMedium" style={{ color: theme.colors.onErrorContainer }}>
                {askQuestion.error instanceof Error ? askQuestion.error.message : t("chat.error")}
              </Text>
            </SurfaceCard>
          ) : null}

          <ScrollView
            contentContainerStyle={{
              gap: 24,
              paddingBottom: 12,
            }}
            style={{ flex: 1 }}
          >
            {sessionEntries.map((entry, index) => (
              <ConversationEntry
                key={`${entry.historyEntryId ?? "live"}-${index}`}
                manualId={manualId}
                playbackKey={`live-answer-${manualId}-${entry.historyEntryId ?? index}`}
                entry={entry}
                isAuthenticated={isAuthenticated}
              />
            ))}
          </ScrollView>

          <Composer
            question={question}
            onChange={setQuestion}
            onSubmit={() => void handleAskQuestion()}
            disabled={!canSubmit}
            isPending={askQuestion.isPending}
          />
        </View>
      ) : (
        <View style={{ gap: 20 }}>
          <Composer
            question={question}
            onChange={setQuestion}
            onSubmit={() => void handleAskQuestion()}
            disabled={!canSubmit}
            isPending={askQuestion.isPending}
            topMode
          />

          {askQuestion.isError ? (
            <SurfaceCard tone="error">
              <Text variant="bodyMedium" style={{ color: theme.colors.onErrorContainer }}>
                {askQuestion.error instanceof Error ? askQuestion.error.message : t("chat.error")}
              </Text>
            </SurfaceCard>
          ) : null}

          <View style={{ gap: 14 }}>
            <Text variant="headlineSmall">{t("chat.historyTitle")}</Text>
            {!isAuthenticated && sortedGuestHistory.length ? (
              <View style={{ gap: 14, paddingBottom: 10 }}>
                {sortedGuestHistory.map((entry) => (
                  <HistoryQuestionCard
                    key={`guest-history-${entry.created_at}-${entry.id}`}
                    manualId={manualId}
                    entry={entry}
                    expanded={expandedEntryId === entry.id}
                    onToggle={() =>
                      setExpandedEntryId((current) => (current === entry.id ? null : entry.id))
                    }
                    isAuthenticated={false}
                  />
                ))}
              </View>
            ) : !isAuthenticated ? (
              <SurfaceCard tone="muted">
                <Text variant="titleMedium">{t("history.guestTitle")}</Text>
                <Text variant="bodyMedium">{t("chat.historyGuestBody")}</Text>
              </SurfaceCard>
            ) : historyQuery.isLoading && !sortedHistory.length ? (
              <LoadingState label={t("history.loading")} />
            ) : historyQuery.isError ? (
              <ErrorState
                message={
                  historyQuery.error instanceof Error ? historyQuery.error.message : t("history.error")
                }
                onRetry={() => void historyQuery.refetch()}
              />
            ) : sortedHistory.length ? (
              <View style={{ gap: 14, paddingBottom: 10 }}>
                {sortedHistory.map((entry) => (
                  <HistoryQuestionCard
                    key={entry.id}
                    manualId={manualId}
                    entry={entry}
                    expanded={expandedEntryId === entry.id}
                    onToggle={() =>
                      setExpandedEntryId((current) => (current === entry.id ? null : entry.id))
                    }
                    isAuthenticated
                  />
                ))}
              </View>
            ) : (
              <SurfaceCard tone="muted">
                <Text variant="titleMedium">{t("chat.historyEmptyTitle")}</Text>
                <Text variant="bodyMedium">{t("chat.historyEmptyBody")}</Text>
              </SurfaceCard>
            )}
          </View>
        </View>
      )}
    </AppShell>
  );
}

function mapGuestHistoryEntryToHistoryQuestion(
  entry: NonNullable<ReturnType<typeof useSessionStore.getState>["guestManualHistory"][string]>[number],
  index: number,
  manualId: number,
  manualTitle: string,
): HistoryQuestion {
  return {
    id: index + 1,
    manual_id: manualId,
    manual_title: manualTitle,
    question: entry.question,
    answer: entry.answer,
    insufficient_context: entry.insufficientContext,
    confidence: entry.confidence,
    sources: entry.sources,
    created_at: entry.createdAt,
  };
}

function Composer({
  question,
  onChange,
  onSubmit,
  disabled,
  isPending,
  topMode = false,
}: {
  question: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  disabled: boolean;
  isPending: boolean;
  topMode?: boolean;
}) {
  const theme = useTheme();
  const { t } = useI18n();

  return (
    <SurfaceCard style={{ padding: 0, overflow: "hidden" }}>
      <View
        style={{
          gap: 12,
          paddingHorizontal: 18,
          paddingVertical: 16,
        }}
      >
        {topMode ? <Text variant="titleMedium">{t("chat.question")}</Text> : null}
        <View
          style={{
            flexDirection: "row",
            alignItems: "flex-end",
            gap: 12,
          }}
        >
          <View
            style={{
              width: 42,
              height: 42,
              borderRadius: 21,
              alignItems: "center",
              justifyContent: "center",
              backgroundColor: theme.colors.surfaceVariant,
            }}
          >
            <MaterialCommunityIcons
              name={topMode ? "book-open-page-variant-outline" : "chat-processing-outline"}
              size={20}
              color={theme.colors.primary}
            />
          </View>
          <View style={{ flex: 1, gap: 10 }}>
            <TextInput
              mode="flat"
              multiline
              value={question}
              onChangeText={onChange}
              placeholder={t("chat.placeholder")}
              style={{
                backgroundColor: "transparent",
                borderRadius: 24,
                minHeight: topMode ? 84 : 64,
              }}
              underlineStyle={{ display: "none" }}
              contentStyle={{ paddingHorizontal: 2, paddingVertical: 10 }}
            />
            <View
              style={{
                flexDirection: "row",
                justifyContent: "flex-end",
              }}
            >
              <Button mode="contained" onPress={onSubmit} disabled={disabled} loading={isPending}>
                {t("chat.ask")}
              </Button>
            </View>
          </View>
        </View>
      </View>
    </SurfaceCard>
  );
}

function ConversationEntry({
  manualId,
  playbackKey,
  entry,
  isAuthenticated,
}: {
  manualId: number;
  playbackKey: string;
  entry: SessionEntry;
  isAuthenticated: boolean;
}) {
  const theme = useTheme();
  const { t } = useI18n();
  const [selectedReason, setSelectedReason] = useState<ReportReason>("incorrect");
  const [reportDetails, setReportDetails] = useState("");
  const [reportSubmitted, setReportSubmitted] = useState(false);
  const [sourcesExpanded, setSourcesExpanded] = useState(false);
  const [reportExpanded, setReportExpanded] = useState(false);
  const reportAnswer = useReportAnswer(entry.historyEntryId);
  const pageSources = useMemo(
    () =>
      Array.from(
        new Map(
          entry.sources
            .slice()
            .sort((left, right) => left.page_number - right.page_number)
            .map((source) => [source.page_number, source]),
        ).values(),
      ),
    [entry.sources],
  );

  const reasonLabels: Record<ReportReason, string> = {
    incorrect: t("report.reason.incorrect"),
    unclear: t("report.reason.unclear"),
    incomplete: t("report.reason.incomplete"),
    irrelevant: t("report.reason.irrelevant"),
  };

  return (
    <View style={{ gap: 18 }}>
      <View style={{ alignItems: "flex-end", gap: 8 }}>
        <View
          style={{
            maxWidth: "84%",
            backgroundColor: theme.colors.surfaceVariant,
            borderRadius: 24,
            borderTopRightRadius: 8,
            paddingHorizontal: 18,
            paddingVertical: 14,
          }}
        >
          <Text variant="bodyLarge">{entry.question}</Text>
        </View>
      </View>

      <View style={{ flexDirection: "row", gap: 14, alignItems: "flex-start" }}>
        <View
          style={{
            width: 36,
            height: 36,
            borderRadius: 18,
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: theme.colors.primary,
            marginTop: 6,
          }}
        >
          <MaterialCommunityIcons name="robot-outline" size={18} color={theme.colors.onPrimary} />
        </View>

        <View style={{ flex: 1, gap: 12 }}>
          <Text
            variant="labelLarge"
            style={{ color: theme.colors.primary, textTransform: "uppercase", letterSpacing: 1 }}
          >
            {t("chat.answer")}
          </Text>
          <Text variant="bodyLarge">{entry.answer}</Text>
          <AudioPlaybackButton
            playbackKey={playbackKey}
            label={t("tts.playAnswer")}
            compact
            fetchAudio={() => manualsApi.answerAudio(manualId, entry.answer)}
          />
          {entry.insufficientContext ? (
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              {t("chat.insufficient")}
            </Text>
          ) : null}
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            {t("chat.confidence")}: {Math.round(entry.confidence * 100)}%
          </Text>
          <CollapsibleInfoBlock
            title={t("chat.sources")}
            expanded={sourcesExpanded}
            onToggle={() => setSourcesExpanded((current) => !current)}
          >
            {pageSources.length ? (
              <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 10 }}>
                {pageSources.map((source) => (
                  <View
                    key={`page-source-${source.page_number}`}
                    style={{
                      minWidth: 112,
                      borderRadius: 14,
                      backgroundColor: theme.colors.elevation.level1,
                      paddingHorizontal: 12,
                      paddingVertical: 10,
                      gap: 4,
                    }}
                  >
                    <Text variant="labelSmall" style={{ color: theme.colors.primary }}>
                      P{source.page_number}
                    </Text>
                    <Text variant="bodySmall">
                      {t("chat.sourcePageOnly", { page: source.page_number })}
                    </Text>
                  </View>
                ))}
              </View>
            ) : (
              <Text variant="bodySmall">{t("chat.noSources")}</Text>
            )}
          </CollapsibleInfoBlock>

          {isAuthenticated && entry.historyEntryId != null ? (
            <CollapsibleInfoBlock
              title={t("report.title")}
              expanded={reportExpanded}
              onToggle={() => setReportExpanded((current) => !current)}
            >
              <View style={{ gap: 12 }}>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  {t("report.subtitle")}
                </Text>
                <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
                  {(["incorrect", "unclear", "incomplete", "irrelevant"] as const).map((reason) => (
                    <Button
                      key={reason}
                      mode={selectedReason === reason ? "contained" : "outlined"}
                      compact
                      onPress={() => setSelectedReason(reason)}
                      disabled={reportAnswer.isPending || reportSubmitted}
                    >
                      {reasonLabels[reason]}
                    </Button>
                  ))}
                </View>
                <TextInput
                  mode="outlined"
                  label={t("report.details")}
                  value={reportDetails}
                  onChangeText={setReportDetails}
                  multiline
                  disabled={reportAnswer.isPending || reportSubmitted}
                  placeholder={t("report.detailsPlaceholder")}
                />
                <Button
                  mode="contained-tonal"
                  loading={reportAnswer.isPending}
                  disabled={reportAnswer.isPending || reportSubmitted}
                  onPress={() => {
                    void reportAnswer
                      .mutateAsync({
                        reason: selectedReason,
                        details: reportDetails.trim() || undefined,
                      })
                      .then(() => setReportSubmitted(true))
                      .catch(() => undefined);
                  }}
                >
                  {t("report.submit")}
                </Button>
                {reportSubmitted ? <Text variant="bodySmall">{t("report.success")}</Text> : null}
                {reportAnswer.isError ? (
                  <Text variant="bodySmall" style={{ color: brandTokens.colors.error }}>
                    {reportAnswer.error instanceof Error ? reportAnswer.error.message : t("report.error")}
                  </Text>
                ) : null}
              </View>
            </CollapsibleInfoBlock>
          ) : null}
        </View>
      </View>
    </View>
  );
}

function CollapsibleInfoBlock({
  title,
  expanded,
  onToggle,
  children,
}: {
  title: string;
  expanded: boolean;
  onToggle: () => void;
  children: ReactNode;
}) {
  const theme = useTheme();

  return (
    <View
      style={{
        borderRadius: 18,
        borderWidth: 1,
        borderColor: theme.colors.outlineVariant,
        overflow: "hidden",
        backgroundColor: theme.colors.elevation.level0,
      }}
    >
      <Pressable onPress={onToggle}>
        <View
          style={{
            minHeight: 52,
            paddingHorizontal: 16,
            paddingVertical: 14,
            flexDirection: "row",
            alignItems: "center",
            justifyContent: "space-between",
            backgroundColor: theme.colors.elevation.level1,
          }}
        >
          <Text variant="titleSmall">{title}</Text>
          <MaterialCommunityIcons
            name={expanded ? "chevron-up" : "chevron-down"}
            size={20}
            color={theme.colors.onSurfaceVariant}
          />
        </View>
      </Pressable>

      {expanded ? (
        <View
          style={{
            padding: 16,
            gap: 12,
            borderTopWidth: 1,
            borderTopColor: theme.colors.outlineVariant,
          }}
        >
          {children}
        </View>
      ) : null}
    </View>
  );
}

function HistoryQuestionCard({
  manualId,
  entry,
  expanded,
  onToggle,
  isAuthenticated,
}: {
  manualId: number;
  entry: HistoryQuestion;
  expanded: boolean;
  onToggle: () => void;
  isAuthenticated?: boolean;
}) {
  const theme = useTheme();
  const { t } = useI18n();

  return (
    <SurfaceCard style={{ padding: 0, overflow: "hidden" }}>
      <Pressable onPress={onToggle}>
        <View style={{ gap: 10, padding: 18 }}>
          <View
            style={{
              flexDirection: "row",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            <Text variant="labelMedium" style={{ color: theme.colors.onSurfaceVariant }}>
              {new Date(entry.created_at).toLocaleString()}
            </Text>
            <MaterialCommunityIcons
              name={expanded ? "chevron-up" : "chevron-down"}
              size={22}
              color={theme.colors.onSurfaceVariant}
            />
          </View>
          <Text variant="titleMedium">{entry.question}</Text>
          <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
            {expanded ? t("chat.collapse") : t("chat.expand")}
          </Text>
        </View>
      </Pressable>

      {expanded ? (
        <View
          style={{
            paddingHorizontal: 18,
            paddingBottom: 18,
            borderTopWidth: 1,
            borderTopColor: theme.colors.outlineVariant,
            gap: 18,
          }}
        >
          <ConversationEntry
            manualId={manualId}
            playbackKey={`history-answer-${manualId}-${entry.id}`}
            entry={{
              question: entry.question,
              answer: entry.answer,
              insufficientContext: entry.insufficient_context,
              confidence: entry.confidence,
              sources: entry.sources,
              historyEntryId: entry.id,
            }}
            isAuthenticated={isAuthenticated ?? true}
          />
        </View>
      ) : null}
    </SurfaceCard>
  );
}
