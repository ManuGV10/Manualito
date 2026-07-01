import { BottomTabBar, type BottomTabBarProps } from "@react-navigation/bottom-tabs";
import { Redirect, Tabs } from "expo-router";
import { Platform, View, useWindowDimensions } from "react-native";
import { MaterialCommunityIcons } from "@expo/vector-icons";
import { BlurView } from "expo-blur";
import { useTheme } from "react-native-paper";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useI18n } from "@/shared/i18n";
import { LoadingState } from "@/shared/components/LoadingState";
import { brandTokens } from "@/shared/theme";
import { useSessionStore } from "@/shared/store/session.store";

export default function TabsLayout() {
  const mode = useSessionStore((state) => state.mode);
  const isHydrated = useSessionStore((state) => state.isHydrated);
  const theme = useTheme();
  const insets = useSafeAreaInsets();
  const { width } = useWindowDimensions();
  const { t } = useI18n();
  const mobileGlassTint = theme.dark ? "dark" : "light";
  const mobileGlassOverlay = theme.dark
    ? "rgba(12, 16, 20, 0.68)"
    : "rgba(255, 250, 245, 0.62)";
  const mobileGlassBorder = theme.dark
    ? "rgba(255, 255, 255, 0.16)"
    : "rgba(255, 255, 255, 0.92)";
  const mobileTabBarWidth = width * 0.9;

  if (!isHydrated) {
    return <LoadingState label={t("common.loadingSession")} />;
  }

  if (!mode) {
    return <Redirect href="/" />;
  }

  return (
    <Tabs
      tabBar={(props) =>
        Platform.OS === "web" ? (
          <BottomTabBar {...props} />
        ) : (
          <FloatingMobileTabBar
            props={props}
            width={mobileTabBarWidth}
            bottom={Math.max(insets.bottom - 6, 10)}
            tint={mobileGlassTint}
            overlayColor={mobileGlassOverlay}
            borderColor={mobileGlassBorder}
            isDark={theme.dark}
          />
        )
      }
      screenOptions={{
        headerShown: false,
        tabBarStyle: {
          display: Platform.OS === "web" ? "none" : "flex",
          backgroundColor: "transparent",
          borderTopWidth: 0,
          height: 64,
          paddingBottom: 5,
          paddingTop: 5,
          paddingHorizontal: 14,
          borderTopLeftRadius: 20,
          borderTopRightRadius: 20,
          position: "relative",
          elevation: 0,
          overflow: "hidden",
        },
        tabBarBackground: () => null,
        tabBarShowLabel: true,
        tabBarLabelPosition: "below-icon",
        tabBarItemStyle: {
          flex: 1,
          paddingHorizontal: 4,
          paddingVertical: 2,
          justifyContent: "center",
        },
        sceneStyle: {
          backgroundColor: theme.colors.background,
        },
        tabBarActiveTintColor: brandTokens.colors.teal,
        tabBarInactiveTintColor: "#8F8F8F",
        tabBarLabelStyle: {
          fontSize: 7,
          fontWeight: "700",
          letterSpacing: 0.1,
          marginTop: 3,
          marginBottom: 1,
        },
        tabBarIconStyle: {
          marginTop: 0,
          marginBottom: 1,
        },
      }}
    >
      <Tabs.Screen
        name="library/index"
        options={{
          title: t("nav.library"),
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="bookshelf" color={color} size={size + 9} />
          ),
        }}
      />
      <Tabs.Screen
        name="explore/index"
        options={{
          title: t("nav.explore"),
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="compass-outline" color={color} size={size + 9} />
          ),
        }}
      />
      <Tabs.Screen
        name="upload/index"
        options={{
          title: t("nav.upload"),
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons name="upload-outline" color={color} size={size + 9} />
          ),
        }}
      />
      <Tabs.Screen
        name="settings/index"
        options={{
          title: t("nav.settings"),
          tabBarIcon: ({ color, size }) => (
            <MaterialCommunityIcons
              name="account-circle-outline"
              color={color}
              size={size + 9}
            />
          ),
        }}
      />
    </Tabs>
  );
}

function FloatingMobileTabBar({
  props,
  width,
  bottom,
  tint,
  overlayColor,
  borderColor,
  isDark,
}: {
  props: BottomTabBarProps;
  width: number;
  bottom: number;
  tint: "light" | "dark";
  overlayColor: string;
  borderColor: string;
  isDark: boolean;
}) {
  return (
    <View
      pointerEvents="box-none"
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom,
        alignItems: "center",
      }}
    >
      <View
        style={{
          width,
          borderRadius: 20,
          overflow: "hidden",
          borderWidth: 1.25,
          borderColor,
          backgroundColor: overlayColor,
          shadowColor: "#000000",
          shadowOpacity: isDark ? 0.28 : 0.12,
          shadowRadius: 22,
          shadowOffset: {
            width: 0,
            height: 10,
          },
        }}
      >
        <BlurView
          tint={tint}
          intensity={isDark ? 72 : 82}
          experimentalBlurMethod="dimezisBlurView"
          style={{
            position: "absolute",
            top: 0,
            right: 0,
            bottom: 0,
            left: 0,
          }}
        />
        <View
          pointerEvents="none"
          style={{
            position: "absolute",
            top: 0,
            right: 0,
            bottom: 0,
            left: 0,
            backgroundColor: overlayColor,
          }}
        />
        <BottomTabBar {...props} />
      </View>
    </View>
  );
}
