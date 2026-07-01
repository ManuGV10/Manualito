import type { ReactNode } from "react";
import { View, type StyleProp, type ViewStyle } from "react-native";
import { useTheme } from "react-native-paper";

type SurfaceCardProps = {
  children: ReactNode;
  padded?: boolean;
  tone?: "default" | "muted" | "accent" | "error";
  style?: StyleProp<ViewStyle>;
  contentStyle?: StyleProp<ViewStyle>;
};

export function SurfaceCard({
  children,
  padded = true,
  tone = "default",
  style,
  contentStyle,
}: SurfaceCardProps) {
  const theme = useTheme();

  const backgroundColor =
    tone === "muted"
      ? theme.colors.surfaceVariant
      : tone === "accent"
        ? theme.colors.primaryContainer
        : tone === "error"
          ? theme.colors.errorContainer
          : theme.colors.elevation.level1;

  return (
    <View
      style={[
        {
          backgroundColor,
          borderRadius: tone === "accent" ? 26 : 24,
          padding: padded ? 20 : 0,
          borderWidth: tone === "default" ? 1 : tone === "muted" ? 1 : 0,
          borderColor:
            tone === "default"
              ? theme.colors.outlineVariant
              : tone === "muted"
                ? theme.colors.outline
                : "transparent",
          shadowColor: theme.colors.onSurface,
          shadowOpacity: tone === "accent" ? 0.08 : 0.035,
          shadowRadius: tone === "accent" ? 22 : 18,
          shadowOffset: { width: 0, height: tone === "accent" ? 12 : 8 },
          elevation: tone === "accent" ? 4 : 1,
          minWidth: 0,
        },
        style,
      ]}
    >
      <View style={[{ gap: 10 }, contentStyle]}>{children}</View>
    </View>
  );
}
