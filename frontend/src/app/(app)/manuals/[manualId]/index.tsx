import { useLocalSearchParams } from "expo-router";

import { ManualDetailScreen } from "@/features/manuals/screens/ManualDetailScreen";

export default function ManualDetailRoute() {
  const params = useLocalSearchParams<{ manualId: string; source?: string }>();

  return (
    <ManualDetailScreen
      manualId={Number(params.manualId)}
      sourceContext={params.source === "explore" ? "explore" : "library"}
    />
  );
}
