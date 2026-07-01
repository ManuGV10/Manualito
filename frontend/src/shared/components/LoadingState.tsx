import { ActivityIndicator, Text, useTheme } from "react-native-paper";
import { View } from "react-native";
import { SurfaceCard } from "@/shared/components/SurfaceCard";

type LoadingStateProps = {
  label?: string;
};

export function LoadingState({ label = "Cargando..." }: LoadingStateProps) {
  const theme = useTheme();

  return (
    <View
      style={{
        alignItems: "center",
        justifyContent: "center",
        paddingVertical: 8,
      }}
    >
      <SurfaceCard>
        <View style={{ alignItems: "center", justifyContent: "center", padding: 20, gap: 14 }}>
          <ActivityIndicator animating size="large" color={theme.colors.primary} />
          <Text variant="bodyMedium" style={{ color: theme.colors.onSurfaceVariant }}>
            {label}
          </Text>
        </View>
      </SurfaceCard>
    </View>
  );
}
