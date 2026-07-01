import { useDeferredValue, useState } from "react";
import { router } from "expo-router";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useWindowDimensions, View } from "react-native";
import { Button, Text } from "react-native-paper";

import { authApi } from "@/features/auth/api/auth.api";
import { manualsApi } from "@/features/manuals/api/manuals.api";
import { adaptManual } from "@/features/manuals/adapters/manuals.adapters";
import { ManualCard } from "@/features/manuals/components/ManualCard";
import { AppShell } from "@/shared/components/AppShell";
import { ErrorState } from "@/shared/components/ErrorState";
import { useI18n } from "@/shared/i18n";
import { LoadingState } from "@/shared/components/LoadingState";
import { queryClient } from "@/shared/query/client";
import { queryKeys } from "@/shared/query/keys";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useSessionStore } from "@/shared/store/session.store";
import { useTheme } from "react-native-paper";

type RepositoryScreenProps = {
  inAppShell?: boolean;
};

export function RepositoryScreen({ inAppShell = false }: RepositoryScreenProps) {
  const { width } = useWindowDimensions();
  const mode = useSessionStore((state) => state.mode);
  const setGuestSession = useSessionStore((state) => state.setGuestSession);
  const theme = useTheme();
  const { t } = useI18n();
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search.trim());
  const isCompactGrid = width < 720;
  const continueAsGuestMutation = useMutation({
    mutationFn: authApi.createGuestSession,
    onSuccess: async (result) => {
      await setGuestSession(result.guest_token, result.session);
      queryClient.clear();
      router.replace("/(app)/(tabs)/library");
    },
  });
  const repositoryQuery = useQuery({
    queryKey: queryKeys.repositoryManuals(deferredSearch),
    queryFn: async () => {
      const manuals = await manualsApi.listPublic(deferredSearch || undefined);
      return manuals.map(adaptManual);
    },
    placeholderData: (previousData) => previousData,
  });

  if (repositoryQuery.isLoading) {
    return <LoadingState label={t("repository.loading")} />;
  }

  if (repositoryQuery.isError) {
    return (
      <ErrorState
        message={
          repositoryQuery.error instanceof Error
            ? repositoryQuery.error.message
            : t("repository.error")
        }
        onRetry={() => void repositoryQuery.refetch()}
      />
    );
  }

  const content = (
    <>
      {!mode ? (
        <View style={{ flexDirection: "row", gap: 12, flexWrap: "wrap" }}>
          <Button
            mode="contained"
            onPress={() => {
              void continueAsGuestMutation.mutateAsync().catch(() => undefined);
            }}
            loading={continueAsGuestMutation.isPending}
            disabled={continueAsGuestMutation.isPending}
          >
            {t("repository.continueGuest")}
          </Button>
          <Button mode="contained-tonal" onPress={() => router.push("/(auth)/login")}>
            {t("landing.login")}
          </Button>
          <Button mode="outlined" onPress={() => router.push("/(auth)/register")}>
            {t("repository.createAccount")}
          </Button>
        </View>
      ) : null}
      {continueAsGuestMutation.isError ? (
        <Text variant="bodyMedium" style={{ color: theme.colors.error }}>
          {continueAsGuestMutation.error instanceof Error
            ? continueAsGuestMutation.error.message
            : t("repository.guestError")}
        </Text>
      ) : null}

      {repositoryQuery.data?.length ? (
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 18 }}>
          {repositoryQuery.data.map((manual) => (
            <View
              key={manual.id}
              style={{
                width: isCompactGrid ? "100%" : 280,
                minWidth: isCompactGrid ? 0 : 280,
                maxWidth: isCompactGrid ? undefined : 280,
                flexGrow: 0,
                flexShrink: 0,
              }}
            >
              <ManualCard manual={manual} sourceContext="explore" />
            </View>
          ))}
        </View>
      ) : (
        <SurfaceCard>
          <Text variant="bodyMedium">
            {deferredSearch ? t("repository.emptySearch") : t("repository.empty")}
          </Text>
        </SurfaceCard>
      )}
    </>
  );

  return (
    <AppShell
      navKey="explore"
      title={inAppShell ? t("repository.titleShell") : t("repository.titlePublic")}
      subtitle={
        inAppShell
          ? t("repository.subtitleShell")
          : t("repository.subtitlePublic")
      }
      withSearch
      searchValue={search}
      onSearchChange={setSearch}
    >
      {content}
    </AppShell>
  );
}
