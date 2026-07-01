import "react-native-gesture-handler";

import { Stack } from "expo-router";
import { QueryClientProvider } from "@tanstack/react-query";
import { StatusBar } from "expo-status-bar";
import { useColorScheme } from "react-native";
import { useEffect } from "react";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { PaperProvider } from "react-native-paper";

import { queryClient } from "@/shared/query/client";
import { GlobalNotificationHost } from "@/shared/components/GlobalNotificationHost";
import { ManualProcessingNotifications } from "@/shared/components/ManualProcessingNotifications";
import { useSessionStore } from "@/shared/store/session.store";
import { darkTheme, lightTheme } from "@/shared/theme";
import { useUIStore } from "@/shared/store/ui.store";

export default function RootLayout() {
  const themeMode = useUIStore((state) => state.themeMode);
  const systemColorScheme = useColorScheme();
  const isDark =
    themeMode === "dark" || (themeMode === "system" && systemColorScheme === "dark");
  const paperTheme = isDark ? darkTheme : lightTheme;

  useEffect(() => {
    void useSessionStore.getState().hydrateSession();
  }, []);

  return (
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <QueryClientProvider client={queryClient}>
          <PaperProvider theme={paperTheme}>
            <StatusBar style={isDark ? "light" : "dark"} />
            <ManualProcessingNotifications />
            <Stack screenOptions={{ headerShown: false }} />
            <GlobalNotificationHost />
          </PaperProvider>
        </QueryClientProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}
