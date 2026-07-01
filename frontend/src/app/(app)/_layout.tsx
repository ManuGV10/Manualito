import { Stack } from "expo-router";

export default function AppLayout() {
  return (
    <Stack>
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="manuals/[manualId]/index" options={{ headerShown: false }} />
      <Stack.Screen name="manuals/[manualId]/chat" options={{ headerShown: false }} />
    </Stack>
  );
}
