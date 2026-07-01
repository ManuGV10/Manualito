import { useDeferredValue, useState } from "react";
import { useWindowDimensions, View } from "react-native";
import { Button, Text } from "react-native-paper";
import { router, type Href } from "expo-router";

import { AppShell } from "@/shared/components/AppShell";
import { useI18n } from "@/shared/i18n";
import { ManualCard } from "@/features/manuals/components/ManualCard";
import { useManuals } from "@/features/manuals/hooks/useManuals";
import { ErrorState } from "@/shared/components/ErrorState";
import { LoadingState } from "@/shared/components/LoadingState";
import { SurfaceCard } from "@/shared/components/SurfaceCard";
import { useSessionStore } from "@/shared/store/session.store";

export function LibraryScreen() {
  const { width } = useWindowDimensions();
  const { data, isLoading, isError, error, refetch } = useManuals();
  const mode = useSessionStore((state) => state.mode);
  const { t } = useI18n();
  const [search, setSearch] = useState("");
  const deferredSearch = useDeferredValue(search);

  const title = mode === "guest" ? t("library.titleGuest") : t("library.titleAuth");
  const description =
    mode === "guest"
      ? t("library.subtitleGuest")
      : t("library.subtitleAuth");
  const emptyState =
    mode === "guest"
      ? t("library.emptyGuest")
      : t("library.emptyAuth");
  const normalizedSearch = deferredSearch.trim().toLocaleLowerCase();
  const isCompactGrid = width < 720;
  const filteredManuals =
    normalizedSearch && data
      ? data.filter((manual) => manual.title.toLocaleLowerCase().includes(normalizedSearch))
      : data ?? [];
  const hasSearch = normalizedSearch.length > 0;

  if (isLoading) {
    return <LoadingState label={t("library.loading")} />;
  }

  if (isError) {
    return (
      <ErrorState
        message={error instanceof Error ? error.message : t("library.error")}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <AppShell
      navKey="library"
      title={title}
      subtitle={description}
      withSearch
      searchValue={search}
      onSearchChange={setSearch}
      headerAccessory={
        <View style={{ flexDirection: "row", gap: 12, flexWrap: "wrap" }}>
          <Button mode="contained" onPress={() => router.push("/(app)/(tabs)/upload")}>
            + {t("library.new")}
          </Button>
          <Button
            mode="contained-tonal"
            onPress={() => router.push("/(app)/(tabs)/explore" as Href)}
          >
            {t("library.explore")}
          </Button>
        </View>
      }
    >
      {data?.length ? (
        filteredManuals.length ? (
          <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 18 }}>
            {filteredManuals.map((manual) => (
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
                <ManualCard manual={manual} sourceContext="library" />
              </View>
            ))}
          </View>
        ) : (
          <SurfaceCard>
            <Text variant="bodyMedium">{hasSearch ? t("library.emptySearch") : emptyState}</Text>
          </SurfaceCard>
        )
      ) : (
        <SurfaceCard>
          <Text variant="bodyMedium">{emptyState}</Text>
        </SurfaceCard>
      )}
    </AppShell>
  );
}
