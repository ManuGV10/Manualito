import { View } from "react-native";
import { Button, Text } from "react-native-paper";
import { SurfaceCard } from "@/shared/components/SurfaceCard";

type ErrorStateProps = {
  title?: string;
  message: string;
  onRetry?: () => void;
};

export function ErrorState({
  title = "Algo no ha ido bien",
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <View style={{ paddingVertical: 8 }}>
      <SurfaceCard tone="error">
        <Text variant="titleMedium">{title}</Text>
        <Text variant="bodyMedium">{message}</Text>
        {onRetry ? (
          <Button mode="contained" onPress={onRetry}>
            Reintentar
          </Button>
        ) : null}
      </SurfaceCard>
    </View>
  );
}
