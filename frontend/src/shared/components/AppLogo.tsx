import { View } from "react-native";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import { Text, useTheme } from "react-native-paper";

type AppLogoProps = {
  compact?: boolean;
  textColor?: string;
  iconBackgroundColor?: string;
  iconColor?: string;
};

export function AppLogo({
  compact = false,
  textColor,
  iconBackgroundColor,
  iconColor,
}: AppLogoProps) {
  const theme = useTheme();
  const iconSize = compact ? 18 : 24;
  const resolvedTextColor = textColor ?? theme.colors.primary;
  const resolvedIconBackgroundColor = iconBackgroundColor ?? theme.colors.primary;
  const resolvedIconColor = iconColor ?? theme.colors.onPrimary;

  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: compact ? 10 : 12 }}>
      <View
        style={{
          width: compact ? 36 : 44,
          height: compact ? 36 : 44,
          borderRadius: compact ? 14 : 18,
          backgroundColor: resolvedIconBackgroundColor,
          alignItems: "center",
          justifyContent: "center",
          shadowColor: "#121212",
          shadowOpacity: 0.08,
          shadowRadius: 18,
          shadowOffset: { width: 0, height: 10 },
          elevation: 3,
        }}
      >
        <MaterialCommunityIcons
          name="book-open-page-variant-outline"
          size={iconSize}
          color={resolvedIconColor}
        />
      </View>
      <View style={{ gap: compact ? 0 : 2 }}>
        <Text
          variant={compact ? "titleLarge" : "headlineSmall"}
          style={{ color: resolvedTextColor, fontWeight: "800" }}
        >
          Manualito
        </Text>
      </View>
    </View>
  );
}
