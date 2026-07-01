import { useLocalSearchParams } from "expo-router";

import { ManualChatScreen } from "@/features/manuals/screens/ManualChatScreen";

export default function ManualChatRoute() {
  const params = useLocalSearchParams<{ manualId: string; source?: string }>();

  return (
    <ManualChatScreen
      manualId={Number(params.manualId)}
      sourceContext={params.source === "explore" ? "explore" : "library"}
    />
  );
}
