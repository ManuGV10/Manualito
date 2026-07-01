import { useState, type ReactNode } from "react";
import { Image, Platform, Pressable, ScrollView, useWindowDimensions, View } from "react-native";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import { router, type Href } from "expo-router";
import { Searchbar, Text, useTheme } from "react-native-paper";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { AppLogo } from "@/shared/components/AppLogo";
import { useI18n } from "@/shared/i18n";
import { useSessionStore } from "@/shared/store/session.store";
import { useUIStore } from "@/shared/store/ui.store";

export type AppNavKey =
  | "library"
  | "explore"
  | "upload"
  | "assistant"
  | "settings";

type AppShellProps = {
  navKey: AppNavKey;
  title?: string;
  subtitle?: string;
  children: ReactNode;
  withSearch?: boolean;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  headerAccessory?: ReactNode;
  scroll?: boolean;
  breadcrumbs?: BreadcrumbItem[];
};

export type BreadcrumbItem = {
  label: string;
  href?: Href;
};

const navigationItems: Array<{
  key: "library" | "explore" | "upload";
  icon: keyof typeof MaterialCommunityIcons.glyphMap;
  href: Href;
}> = [
  { key: "library", icon: "bookshelf", href: "/(app)/(tabs)/library" },
  { key: "explore", icon: "compass-outline", href: "/(app)/(tabs)/explore" as Href },
  { key: "upload", icon: "upload-outline", href: "/(app)/(tabs)/upload" },
];

export function AppShell({
  navKey,
  title,
  subtitle,
  children,
  withSearch = false,
  searchValue = "",
  onSearchChange,
  searchPlaceholder,
  headerAccessory,
  scroll = true,
  breadcrumbs,
}: AppShellProps) {
  const theme = useTheme();
  const { width } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const sessionMode = useSessionStore((state) => state.mode);
  const webSidebarCollapsed = useUIStore((state) => state.webSidebarCollapsed);
  const toggleWebSidebarCollapsed = useUIStore((state) => state.toggleWebSidebarCollapsed);
  const profileImageUri = useUIStore((state) => state.profileImageUri);
  const notificationHistory = useUIStore((state) => state.notificationHistory);
  const notificationCenterOpen = useUIStore((state) => state.notificationCenterOpen);
  const openNotificationCenter = useUIStore((state) => state.openNotificationCenter);
  const closeNotificationCenter = useUIStore((state) => state.closeNotificationCenter);
  const { t } = useI18n();
  const [collapsedLogoHovered, setCollapsedLogoHovered] = useState(false);
  const [compactWebNavOpen, setCompactWebNavOpen] = useState(false);
  const isWebShell = Platform.OS === "web" && width >= 960;
  const isCompactWebShell = Platform.OS === "web" && width < 960;
  const localizedNavigationItems = navigationItems.map((item) => ({
    ...item,
    label:
      item.key === "library"
        ? t("nav.library")
        : item.key === "explore"
          ? t("nav.explore")
          : t("nav.upload"),
  }));
  const compactWebNavigationItems: Array<{
    key: "library" | "explore" | "upload" | "settings";
    icon: keyof typeof MaterialCommunityIcons.glyphMap;
    href: Href;
    label: string;
  }> = [
    ...localizedNavigationItems,
    {
      key: "settings",
      icon: "account-circle-outline",
      href: "/(app)/(tabs)/settings",
      label: t("nav.settings"),
    },
  ];
  const resolvedSearchPlaceholder = searchPlaceholder ?? t("common.searchPlaceholder");
  const unreadNotifications = notificationHistory.filter((item) => !item.read).length;

  if (!isWebShell) {
    const Content = scroll ? ScrollView : View;
    const mobileContentStyle = {
      paddingHorizontal: 20,
      paddingTop: Math.max(insets.top, 18),
      paddingBottom: Math.max(insets.bottom + 120, 120),
      gap: 20,
      backgroundColor: theme.colors.background,
      flexGrow: 1,
    } as const;

    return (
      <View style={{ flex: 1, backgroundColor: theme.colors.background }}>
        {isCompactWebShell ? (
          <View
            style={{
              position: "absolute",
              inset: 0,
              zIndex: 30,
              flexDirection: "row",
              pointerEvents: compactWebNavOpen ? "auto" : "none",
            }}
          >
            <View
              style={{
                width: 278,
                paddingHorizontal: 18,
                paddingTop: Math.max(insets.top, 18),
                paddingBottom: 24,
                gap: 18,
                backgroundColor: theme.colors.elevation.level1,
                borderRightWidth: 1,
                borderRightColor: theme.colors.outlineVariant,
                transform: [{ translateX: compactWebNavOpen ? 0 : -294 }],
                opacity: compactWebNavOpen ? 1 : 0,
                transitionProperty: "transform, opacity" as never,
                transitionDuration: "220ms" as never,
                transitionTimingFunction: "ease" as never,
              }}
            >
              <View
                style={{
                  flexDirection: "row",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 12,
                }}
              >
                <AppLogo compact />
                <Pressable
                  onPress={() => setCompactWebNavOpen(false)}
                  style={{
                    width: 42,
                    height: 42,
                    borderRadius: 21,
                    alignItems: "center",
                    justifyContent: "center",
                    backgroundColor: theme.colors.surfaceVariant,
                  }}
                >
                  <MaterialCommunityIcons
                    name="dock-left"
                    size={20}
                    color={theme.colors.onSurfaceVariant}
                  />
                </Pressable>
              </View>

              <View style={{ gap: 8 }}>
                {compactWebNavigationItems.map((item) => {
                  const active = navKey === item.key;

                  return (
                    <Pressable
                      key={item.key}
                      onPress={() => {
                        setCompactWebNavOpen(false);
                        router.push(item.href);
                      }}
                      style={{
                        flexDirection: "row",
                        alignItems: "center",
                        gap: 12,
                        borderRadius: 20,
                        paddingHorizontal: 16,
                        paddingVertical: 14,
                        backgroundColor: active ? theme.colors.primary : "transparent",
                      }}
                    >
                      <MaterialCommunityIcons
                        name={item.icon}
                        size={22}
                        color={active ? theme.colors.onPrimary : theme.colors.onSurfaceVariant}
                      />
                      <Text
                        variant="titleMedium"
                        style={{
                          color: active ? theme.colors.onPrimary : theme.colors.onSurface,
                          fontWeight: active ? "800" : "600",
                        }}
                      >
                        {item.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <Pressable
              onPress={() => setCompactWebNavOpen(false)}
              style={{
                flex: 1,
                backgroundColor: compactWebNavOpen ? "rgba(0,0,0,0.28)" : "rgba(0,0,0,0)",
                opacity: compactWebNavOpen ? 1 : 0,
                transitionProperty: "opacity, background-color" as never,
                transitionDuration: "220ms" as never,
                transitionTimingFunction: "ease" as never,
              }}
            />
          </View>
        ) : null}

        <Content
          {...(scroll
            ? { contentContainerStyle: mobileContentStyle }
            : { style: mobileContentStyle })}
        >
          <View
            style={{
              flexDirection: "row",
              alignItems: "center",
              justifyContent: "space-between",
              gap: 12,
            }}
          >
            {isCompactWebShell ? (
              <Pressable
                onPress={() => setCompactWebNavOpen(true)}
                style={{
                  flexDirection: "row",
                  alignItems: "center",
                  gap: 10,
                  borderRadius: 18,
                }}
              >
                <AppLogo compact />
              </Pressable>
            ) : (
              <AppLogo compact />
            )}
            <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
              <Pressable
                onPress={() => {
                  if (notificationCenterOpen) {
                    closeNotificationCenter();
                    return;
                  }

                  openNotificationCenter();
                }}
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 22,
                  backgroundColor: theme.colors.elevation.level2,
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <MaterialCommunityIcons
                  name="bell-outline"
                  size={22}
                  color={theme.colors.onSurfaceVariant}
                />
                {unreadNotifications > 0 ? (
                  <View
                    style={{
                      position: "absolute",
                      top: 8,
                      right: 8,
                      width: 10,
                      height: 10,
                      borderRadius: 5,
                      backgroundColor: theme.colors.error,
                    }}
                  />
                ) : null}
              </Pressable>
              <Pressable
                onPress={() => router.push("/settings")}
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 22,
                  backgroundColor: theme.colors.elevation.level2,
                  alignItems: "center",
                  justifyContent: "center",
                  overflow: "hidden",
                }}
              >
                {profileImageUri ? (
                  <Image source={{ uri: profileImageUri }} style={{ width: 44, height: 44 }} />
                ) : (
                  <MaterialCommunityIcons
                    name={
                      sessionMode === "authenticated"
                        ? "account-circle-outline"
                        : "account-outline"
                    }
                    size={24}
                    color={theme.colors.primary}
                  />
                )}
              </Pressable>
            </View>
          </View>

          {(breadcrumbs?.length || title || subtitle) && (
            <View style={{ gap: 8 }}>
              {breadcrumbs?.length ? <Breadcrumbs crumbs={breadcrumbs} compact /> : null}
              {title ? (
                <Text variant="displaySmall" style={{ color: theme.colors.onSurface }}>
                  {title}
                </Text>
              ) : null}
              {subtitle ? (
                <Text
                  variant="bodyLarge"
                  style={{ color: theme.colors.onSurfaceVariant, maxWidth: 560 }}
                >
                  {subtitle}
                </Text>
              ) : null}
            </View>
          )}

          {withSearch ? (
            <Searchbar
              placeholder={resolvedSearchPlaceholder}
              value={searchValue}
              onChangeText={onSearchChange}
              style={{
                borderRadius: 24,
                backgroundColor: theme.colors.elevation.level1,
              }}
              inputStyle={{ color: theme.colors.onSurface }}
              iconColor={theme.colors.onSurfaceVariant}
              placeholderTextColor={theme.colors.onSurfaceVariant}
              elevation={0}
            />
          ) : null}

          {headerAccessory}
          {children}
        </Content>
      </View>
    );
  }

  const Content = scroll ? ScrollView : View;
  const webContentStyle = {
    flexGrow: 1,
    paddingHorizontal: 36,
    paddingTop: 20,
    paddingBottom: 32,
    gap: 18,
  } as const;
  const sidebarWidth = webSidebarCollapsed ? 86 : 276;
  const webSidebarStyle: any = {
    width: sidebarWidth,
    paddingHorizontal: webSidebarCollapsed ? 14 : 24,
    paddingTop: 20,
    paddingBottom: 24,
    gap: 20,
    borderRightWidth: 1,
    borderRightColor: theme.colors.outlineVariant,
    backgroundColor: theme.colors.elevation.level1,
    transitionProperty: "width, padding, transform",
    transitionDuration: "220ms",
    transitionTimingFunction: "ease",
    overflow: "hidden",
  };

  return (
    <View style={{ flex: 1, flexDirection: "row", backgroundColor: theme.colors.background }}>
      <View style={webSidebarStyle}>
        <View
          style={{
            flexDirection: webSidebarCollapsed ? "column" : "row",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 12,
          }}
        >
          {webSidebarCollapsed ? (
            <Pressable
              onPress={toggleWebSidebarCollapsed}
              onHoverIn={() => setCollapsedLogoHovered(true)}
              onHoverOut={() => setCollapsedLogoHovered(false)}
              style={{
                width: 48,
                height: 48,
                borderRadius: 18,
                alignItems: "center",
                justifyContent: "center",
                backgroundColor: collapsedLogoHovered
                  ? theme.colors.surfaceVariant
                  : theme.colors.primary,
                alignSelf: "center",
              }}
            >
              <MaterialCommunityIcons
                name={
                  collapsedLogoHovered
                    ? "chevron-double-right"
                    : "book-open-page-variant-outline"
                }
                size={22}
                color={
                  collapsedLogoHovered ? theme.colors.onSurfaceVariant : theme.colors.onPrimary
                }
              />
            </Pressable>
          ) : (
            <>
              <AppLogo compact={false} />
              <Pressable
                onPress={toggleWebSidebarCollapsed}
                style={{
                  width: 42,
                  height: 42,
                  borderRadius: 21,
                  alignItems: "center",
                  justifyContent: "center",
                  backgroundColor: theme.colors.surfaceVariant,
                }}
              >
                <MaterialCommunityIcons
                  name="dock-left"
                  size={20}
                  color={theme.colors.onSurfaceVariant}
                />
              </Pressable>
            </>
          )}
        </View>

        <View style={{ gap: 10 }}>
          {localizedNavigationItems.map((item) => {
            const active = navKey === item.key;

            return (
              <Pressable
                key={item.key}
                onPress={() => router.push(item.href)}
                style={{
                  flexDirection: "row",
                  alignItems: "center",
                  gap: 12,
                  justifyContent: webSidebarCollapsed ? "center" : "flex-start",
                  borderRadius: 22,
                  paddingHorizontal: 16,
                  paddingVertical: 14,
                  backgroundColor: active ? theme.colors.primary : "transparent",
                }}
              >
                <MaterialCommunityIcons
                  name={item.icon}
                  size={22}
                  color={active ? theme.colors.onPrimary : theme.colors.onSurfaceVariant}
                />
                {!webSidebarCollapsed ? (
                  <Text
                    variant="titleMedium"
                    style={{
                      color: active ? theme.colors.onPrimary : theme.colors.onSurfaceVariant,
                      fontWeight: active ? "800" : "600",
                    }}
                  >
                    {item.label}
                  </Text>
                ) : null}
              </Pressable>
            );
          })}
        </View>
      </View>

      <Content
        {...(scroll ? { contentContainerStyle: webContentStyle } : { style: webContentStyle })}
      >
        <View
          style={{
            flexDirection: "row",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 16,
          }}
        >
          {withSearch ? (
            <Searchbar
              placeholder={resolvedSearchPlaceholder}
              value={searchValue}
              onChangeText={onSearchChange}
              style={{
                flex: 1,
                maxWidth: 620,
                borderRadius: 999,
                backgroundColor: theme.colors.elevation.level1,
              }}
              inputStyle={{ color: theme.colors.onSurface }}
              iconColor={theme.colors.onSurfaceVariant}
              placeholderTextColor={theme.colors.onSurfaceVariant}
              elevation={0}
            />
          ) : (
            <View />
          )}

          <View style={{ flexDirection: "row", alignItems: "center", gap: 16 }}>
            <Pressable
              onPress={() => {
                if (notificationCenterOpen) {
                  closeNotificationCenter();
                  return;
                }

                openNotificationCenter();
              }}
              style={{
                width: 42,
                height: 42,
                borderRadius: 21,
                alignItems: "center",
                justifyContent: "center",
                backgroundColor: theme.colors.surfaceVariant,
              }}
            >
              <MaterialCommunityIcons
                name="bell-outline"
                size={22}
                color={theme.colors.onSurfaceVariant}
              />
              {unreadNotifications > 0 ? (
                <View
                  style={{
                    position: "absolute",
                    top: 9,
                    right: 9,
                    width: 10,
                    height: 10,
                    borderRadius: 5,
                    backgroundColor: theme.colors.error,
                  }}
                />
              ) : null}
            </Pressable>
            <Pressable
              onPress={() => router.push("/settings")}
              style={{
                width: 44,
                height: 44,
                borderRadius: 22,
                backgroundColor: theme.colors.surfaceVariant,
                alignItems: "center",
                justifyContent: "center",
                overflow: "hidden",
              }}
            >
              {profileImageUri ? (
                <Image source={{ uri: profileImageUri }} style={{ width: 44, height: 44 }} />
              ) : (
                <MaterialCommunityIcons
                  name={sessionMode === "authenticated" ? "account-circle-outline" : "account-outline"}
                  size={22}
                  color={theme.colors.primary}
                />
              )}
            </Pressable>
          </View>
        </View>

        {(breadcrumbs?.length || title || subtitle) && (
          <View style={{ gap: 4, maxWidth: 820 }}>
            {breadcrumbs?.length ? <Breadcrumbs crumbs={breadcrumbs} /> : null}
            {title ? (
              <Text
                variant={breadcrumbs?.length ? "headlineLarge" : "displayMedium"}
                style={{ color: theme.colors.onSurface, maxWidth: 820 }}
              >
                {title}
              </Text>
            ) : null}
            {subtitle ? (
              <Text
                variant={breadcrumbs?.length ? "titleLarge" : "headlineSmall"}
                style={{ color: theme.colors.onSurfaceVariant }}
              >
                {subtitle}
              </Text>
            ) : null}
          </View>
        )}

        {headerAccessory}
        {children}
      </Content>
    </View>
  );
}

function Breadcrumbs({
  crumbs,
  compact = false,
}: {
  crumbs: BreadcrumbItem[];
  compact?: boolean;
}) {
  const theme = useTheme();

  return (
    <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
      <Pressable
        onPress={() => router.back()}
        style={{ flexDirection: "row", alignItems: "center", gap: 6 }}
      >
        <MaterialCommunityIcons
          name="arrow-left"
          size={compact ? 16 : 18}
          color={theme.colors.onSurfaceVariant}
        />
      </Pressable>
      {crumbs.map((crumb, index) => (
        <View
          key={`${crumb.label}-${index}`}
          style={{ flexDirection: "row", alignItems: "center", gap: 8 }}
        >
          <MaterialCommunityIcons
            name="chevron-right"
            size={compact ? 16 : 18}
            color={theme.colors.onSurfaceVariant}
          />
          {crumb.href ? (
            <Pressable
              onPress={() => {
                if (crumb.href) {
                  router.push(crumb.href);
                }
              }}
            >
              <Text
                variant={compact ? "labelMedium" : "labelLarge"}
                style={{ color: theme.colors.onSurfaceVariant }}
              >
                {crumb.label}
              </Text>
            </Pressable>
          ) : (
            <Text
              variant={compact ? "labelMedium" : "labelLarge"}
              style={{ color: theme.colors.onSurface }}
            >
              {crumb.label}
            </Text>
          )}
        </View>
      ))}
    </View>
  );
}
