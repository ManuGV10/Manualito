import { Text, useTheme } from "react-native-paper";

type StatusBadgeTone = "default" | "success" | "warning" | "error" | "info";

type StatusBadgeProps = {
  label: string;
  tone?: StatusBadgeTone;
};

export function StatusBadge({ label, tone = "default" }: StatusBadgeProps) {
  const theme = useTheme();
  const palette =
    tone === "success"
      ? {
          background: theme.colors.primaryContainer,
          color: theme.colors.onPrimaryContainer,
          border: theme.colors.primary,
        }
      : tone === "warning"
        ? {
            background: theme.colors.secondaryContainer,
            color: theme.colors.onSecondaryContainer,
            border: theme.colors.secondary,
          }
        : tone === "error"
          ? {
              background: theme.colors.errorContainer,
              color: theme.colors.onErrorContainer,
              border: theme.colors.error,
            }
          : tone === "info"
            ? {
                background: theme.colors.tertiaryContainer,
                color: theme.colors.onTertiaryContainer,
                border: theme.colors.tertiary,
              }
            : {
                background: theme.colors.elevation.level2,
                color: theme.colors.onSurfaceVariant,
                border: theme.colors.outlineVariant,
              };

  return (
    <Text
      variant="labelSmall"
      style={{
        alignSelf: "flex-start",
        backgroundColor: palette.background,
        color: palette.color,
        paddingHorizontal: 10,
        paddingVertical: 5,
        borderRadius: 14,
        overflow: "hidden",
        letterSpacing: 0.35,
        textTransform: "none",
        fontWeight: "700",
        borderWidth: 1,
        borderColor: palette.border,
      }}
    >
      {label}
    </Text>
  );
}
