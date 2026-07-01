import { Platform, Pressable, ScrollView, View } from "react-native";
import { router } from "expo-router";
import { Dialog, Portal, Surface, Text, useTheme } from "react-native-paper";

import { useI18n } from "@/shared/i18n";
import { useUIStore } from "@/shared/store/ui.store";

export function GlobalNotificationHost() {
  const theme = useTheme();
  const { t } = useI18n();
  const notificationHistory = useUIStore((state) => state.notificationHistory);
  const notificationCenterOpen = useUIStore((state) => state.notificationCenterOpen);
  const closeNotificationCenter = useUIStore((state) => state.closeNotificationCenter);

  const renderNotificationList = () =>
    notificationHistory.length === 0 ? (
      <Text variant="bodyMedium">{t("notifications.empty")}</Text>
    ) : (
      <ScrollView style={{ maxHeight: 420 }} contentContainerStyle={{ gap: 10 }}>
        {notificationHistory.map((notification) => (
          <Pressable
            key={notification.id}
            onPress={() => {
              closeNotificationCenter();
              if (notification.manualId) {
                router.push({
                  pathname: "/(app)/manuals/[manualId]",
                  params: {
                    manualId: String(notification.manualId),
                    source: "library",
                  },
                });
              }
            }}
            style={{
              borderRadius: 16,
              padding: 14,
              borderWidth: 1,
              borderColor: notification.read ? theme.colors.outlineVariant : theme.colors.primary,
              backgroundColor: notification.read
                ? theme.colors.elevation.level1
                : theme.colors.elevation.level2,
              gap: 6,
            }}
          >
            <Text variant="titleSmall">{notification.message}</Text>
            <Text variant="bodySmall" style={{ color: theme.colors.onSurfaceVariant }}>
              {new Date(notification.createdAt).toLocaleString()}
            </Text>
          </Pressable>
        ))}
      </ScrollView>
    );

  return (
    <>
      <Portal>
        {Platform.OS === "web" ? (
          notificationCenterOpen ? (
            <View
              pointerEvents="box-none"
              style={{
                position: "absolute",
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
              }}
            >
              <Pressable
                onPress={closeNotificationCenter}
                style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0 }}
              />
              <Surface
                elevation={4}
                style={{
                  position: "absolute",
                  top: 74,
                  right: 24,
                  width: 380,
                  maxHeight: 520,
                  borderRadius: 24,
                  padding: 18,
                  gap: 14,
                  backgroundColor: theme.colors.elevation.level2,
                }}
              >
                <View
                  style={{
                    flexDirection: "row",
                    alignItems: "center",
                    justifyContent: "space-between",
                  }}
                >
                  <Text variant="titleLarge">{t("notifications.centerTitle")}</Text>
                  <Pressable onPress={closeNotificationCenter}>
                    <Text variant="labelLarge" style={{ color: theme.colors.primary }}>
                      {t("detail.cancel")}
                    </Text>
                  </Pressable>
                </View>
                {renderNotificationList()}
              </Surface>
            </View>
          ) : null
        ) : (
          <Dialog
            visible={notificationCenterOpen}
            onDismiss={closeNotificationCenter}
            style={{ maxWidth: 520, alignSelf: "center", width: "92%" }}
          >
            <Dialog.Title>{t("notifications.centerTitle")}</Dialog.Title>
            <Dialog.Content>{renderNotificationList()}</Dialog.Content>
          </Dialog>
        )}
      </Portal>
    </>
  );
}
