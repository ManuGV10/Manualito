import { MaterialCommunityIcons } from "@expo/vector-icons";
import { View, useWindowDimensions } from "react-native";
import { Button, Text, useTheme, type MD3Theme } from "react-native-paper";

import type { Manual } from "@/features/manuals/types/manual.types";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { StatusBadge } from "@/shared/components/StatusBadge";
import { brandTokens } from "@/shared/theme";
import { useI18n } from "@/shared/i18n";
import { getManualVisibilityLabel } from "@/features/manuals/utils/manual-visibility";

type ManualProcessingViewProps = {
  manual: Manual;
  onRetry?: () => void;
  isRetrying?: boolean;
  retryError?: string | null;
};

type StepState = "complete" | "active" | "pending";

export function ManualProcessingView({
  manual,
  onRetry,
  isRetrying = false,
  retryError = null,
}: ManualProcessingViewProps) {
  const theme = useTheme();
  const { width } = useWindowDimensions();
  const { t } = useI18n();
  const progress = manual.progress ?? derivePipelineProgress(manual);
  const percentage = Math.max(5, Math.round(progress * 100));
  const steps = getProcessingSteps(manual);
  const isWideLayout = width >= 1120;
  const isError = manual.status === "ERROR";

  return (
    <View style={{ width: "100%" }}>
      <SurfaceCard>
        <View style={{ gap: 18 }}>
          <View
            style={{
              flexDirection: isWideLayout ? "row" : "column",
              alignItems: isWideLayout ? "center" : "flex-start",
              justifyContent: "space-between",
              gap: 20,
            }}
          >
            <View style={{ flexDirection: "row", alignItems: "center", gap: 18, flex: 1 }}>
              <View
                style={{
                  width: 164,
                  height: 164,
                  borderRadius: 82,
                  borderWidth: 7,
                  borderColor: theme.colors.outlineVariant,
                  alignItems: "center",
                  justifyContent: "center",
                  backgroundColor: theme.colors.surface,
                }}
              >
                <View
                  style={{
                    position: "absolute",
                    inset: 0,
                    borderRadius: 82,
                    borderWidth: 7,
                    borderTopColor: isError ? theme.colors.error : brandTokens.colors.teal,
                    borderRightColor:
                      progress >= 0.25
                        ? isError
                          ? theme.colors.error
                          : brandTokens.colors.teal
                        : "transparent",
                    borderBottomColor:
                      progress >= 0.5
                        ? isError
                          ? theme.colors.error
                          : brandTokens.colors.teal
                        : "transparent",
                    borderLeftColor:
                      progress >= 0.75
                        ? isError
                          ? theme.colors.error
                          : brandTokens.colors.teal
                        : "transparent",
                    transform: [{ rotate: "-35deg" }],
                  }}
                />
                <Text variant="displaySmall">{percentage}%</Text>
                <Text
                  variant="labelMedium"
                  style={{
                    color: isError ? theme.colors.error : brandTokens.colors.warning,
                    letterSpacing: 1.2,
                  }}
                >
                  {isError ? "ERROR" : "ANALIZANDO"}
                </Text>
              </View>

              <View style={{ gap: 10, flex: 1 }}>
                <View
                  style={{
                    flexDirection: "row",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 12,
                    flexWrap: "wrap",
                  }}
                >
                  <Text variant="headlineSmall" style={{ flex: 1 }}>
                    {manual.title}
                  </Text>
                  <StatusBadge
                    label={getManualVisibilityLabel(t, manual.visibility)}
                    tone={isError ? "error" : "warning"}
                  />
                </View>
                <Text variant="bodyLarge" style={{ color: theme.colors.onSurfaceVariant }}>
                  {isError
                    ? "El procesamiento se ha detenido antes de dejar el manual listo para consulta."
                    : "Manualito completa OCR, indexado RAG y resumen antes de abrir el detalle final."}
                </Text>
                <View
                  style={{
                    height: 12,
                    borderRadius: 999,
                    backgroundColor: theme.colors.outlineVariant,
                    overflow: "hidden",
                  }}
                >
                  <View
                    style={{
                      width: `${Math.max(6, Math.round(progress * 100))}%`,
                      height: "100%",
                      borderRadius: 999,
                      backgroundColor: isError ? theme.colors.error : theme.colors.primary,
                    }}
                  />
                </View>
                <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
                  {buildProgressMessage(manual, isError)}
                </Text>
                {manual.errorMessage ? (
                  <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
                    {manual.errorMessage}
                  </Text>
                ) : null}
                {retryError ? (
                  <Text variant="bodySmall" style={{ color: theme.colors.error }}>
                    {retryError}
                  </Text>
                ) : null}
                {isError && onRetry ? (
                  <Button
                    mode="contained"
                    onPress={onRetry}
                    loading={isRetrying}
                    disabled={isRetrying}
                    style={{ alignSelf: "flex-start" }}
                  >
                    Reintentar procesamiento
                  </Button>
                ) : null}
              </View>
            </View>
          </View>

          <View style={{ gap: 14 }}>
            {steps.map((step) => (
              <View
                key={step.label}
                style={buildStepContainerStyle(step.state, theme, isError)}
              >
                <View style={{ flexDirection: "row", alignItems: "center", gap: 14, flex: 1 }}>
                  <View
                    style={buildStepDotStyle(step.state, theme, isError)}
                  >
                    {step.state === "complete" ? (
                      <MaterialCommunityIcons name="check" size={14} color="#fff" />
                    ) : step.state === "active" ? (
                      <View
                        style={{
                          width: 8,
                          height: 8,
                          borderRadius: 4,
                          backgroundColor: isError ? theme.colors.error : brandTokens.colors.teal,
                        }}
                      />
                    ) : null}
                  </View>
                  <Text
                    variant="titleMedium"
                    style={{
                      color:
                        step.state === "active"
                          ? isError
                            ? theme.colors.onErrorContainer
                            : theme.colors.onPrimaryContainer
                          : step.state === "pending"
                            ? theme.colors.onSurfaceVariant
                            : theme.colors.onSurface,
                    }}
                  >
                    {step.label}
                  </Text>
                </View>
                <Text
                  variant="labelMedium"
                  style={{
                    color:
                      step.state === "active"
                        ? isError
                          ? theme.colors.onErrorContainer
                          : theme.colors.onPrimaryContainer
                        : step.state === "complete"
                          ? isError
                            ? theme.colors.error
                            : brandTokens.colors.teal
                        : theme.colors.onSurfaceVariant,
                  }}
                >
                  {step.state === "complete"
                    ? "COMPLETE"
                    : step.state === "active"
                      ? "IN PROGRESS"
                      : "PENDING"}
                </Text>
              </View>
            ))}
          </View>
        </View>
      </SurfaceCard>
    </View>
  );
}

function buildStepContainerStyle(
  state: StepState,
  theme: MD3Theme,
  isError: boolean,
) {
  return {
    flexDirection: "row" as const,
    alignItems: "center" as const,
    justifyContent: "space-between" as const,
    gap: 16,
    paddingHorizontal: 18,
    paddingVertical: 14,
    borderRadius: 18,
    backgroundColor:
      state === "active"
        ? isError
          ? theme.colors.errorContainer
          : theme.colors.primaryContainer
        : state === "complete"
          ? theme.colors.elevation.level2
          : "transparent",
    borderWidth: state === "active" || state === "pending" ? 1 : 0,
    borderColor:
      state === "active"
        ? isError
          ? theme.colors.error
          : theme.colors.primary
        : state === "pending"
          ? theme.colors.outlineVariant
          : "transparent",
  };
}

function buildStepDotStyle(
  state: StepState,
  theme: MD3Theme,
  isError: boolean,
) {
  return {
    width: 24,
    height: 24,
    borderRadius: 12,
    alignItems: "center" as const,
    justifyContent: "center" as const,
    backgroundColor:
      state === "complete"
        ? isError
          ? theme.colors.error
          : brandTokens.colors.teal
        : state === "active"
          ? isError
            ? theme.colors.error
            : theme.colors.primary
          : "transparent",
    borderWidth: state === "pending" ? 2 : 0,
    borderColor: state === "pending" ? theme.colors.outlineVariant : "transparent",
  };
}

function derivePipelineProgress(manual: Manual) {
  const { status, ragStatus, processedPages, totalPages } = manual;

  if (status === "READY") {
    return 1;
  }

  if (status === "ERROR") {
    if (ragStatus === "READY") {
      return 0.9;
    }
    if (totalPages && processedPages) {
      return Math.min(0.78, 0.18 + (processedPages / totalPages) * 0.52);
    }
    return 0.42;
  }

  switch (status) {
    case "CREATED":
      return 0.04;
    case "UPLOADED":
      return 0.1;
    case "PROCESSING":
      return 0.16;
    case "OCR_RUNNING": {
      const ratio = totalPages && totalPages > 0 ? (processedPages ?? 0) / totalPages : 0.12;
      return 0.18 + Math.min(Math.max(ratio, 0), 1) * 0.5;
    }
    case "OCR_COMPLETED":
      return ragStatus === "READY" ? 0.84 : 0.72;
    default:
      return 0.08;
  }
}

function buildProgressMessage(manual: Manual, isError: boolean) {
  if (isError) {
    return manual.ragStatus === "READY"
      ? "El contenido ya está indexado. El siguiente reintento regenerará solo el resumen final."
      : "El manual falló antes de completar el pipeline. El siguiente reintento volverá a procesarlo desde los archivos ya subidos.";
  }

  if (manual.status === "OCR_RUNNING" && manual.totalPages) {
    return `${manual.processedPages ?? 0}/${manual.totalPages} páginas analizadas. Después se completarán el índice semántico y el resumen final.`;
  }

  if (manual.status === "OCR_COMPLETED" && manual.ragStatus === "READY") {
    return "El contenido ya está listo y Manualito está cerrando el resumen canónico antes de abrir el detalle.";
  }

  if (manual.status === "OCR_COMPLETED") {
    return "El OCR ha terminado y ahora se está consolidando el índice semántico del manual.";
  }

  if (manual.status === "UPLOADED" || manual.status === "PROCESSING") {
    return "Los archivos ya están guardados y el pipeline está arrancando el procesamiento del manual.";
  }

  return "Manualito está preparando el análisis del manual.";
}

function getProcessingSteps(manual: Manual) {
  const { status, ragStatus } = manual;

  if (status === "ERROR") {
    const summaryFailed = ragStatus === "READY";
    return [
      { label: "Archivos recibidos", state: "complete" as StepState },
      { label: "Preparando procesamiento", state: "complete" as StepState },
      {
        label: "Extrayendo e indexando contenido",
        state: summaryFailed ? ("complete" as StepState) : ("active" as StepState),
      },
      {
        label: "Generando resumen",
        state: summaryFailed ? ("active" as StepState) : ("pending" as StepState),
      },
      { label: "Listo para consultar", state: "pending" as StepState },
    ] satisfies Array<{ label: string; state: StepState }>;
  }

  return [
    {
      label: "Archivos recibidos",
      state: status === "CREATED" ? "pending" : "complete",
    },
    {
      label: "Preparando procesamiento",
      state:
        status === "UPLOADED"
          ? "active"
          : status === "PROCESSING" ||
              status === "OCR_RUNNING" ||
              status === "OCR_COMPLETED" ||
              status === "READY"
            ? "complete"
            : "pending",
    },
    {
      label: "Extrayendo e indexando contenido",
      state:
        ragStatus === "READY"
          ? "complete"
          : status === "PROCESSING" || status === "OCR_RUNNING" || status === "OCR_COMPLETED"
            ? "active"
            : "pending",
    },
    {
      label: "Generando resumen",
      state:
        status === "READY"
          ? "complete"
          : status === "OCR_COMPLETED" && ragStatus === "READY"
            ? "active"
            : "pending",
    },
    {
      label: "Listo para consultar",
      state: status === "READY" ? "active" : "pending",
    },
  ] satisfies Array<{ label: string; state: StepState }>;
}
