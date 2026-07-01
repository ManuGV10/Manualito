import { create } from "zustand";
import type { AppLanguage } from "@/shared/i18n";

export type ThemeMode = "light" | "dark" | "system";

export type UINotification = {
  id: string;
  message: string;
  tone: "info" | "success" | "error";
  manualId?: number;
  createdAt: string;
  read: boolean;
};

type UIState = {
  themeMode: ThemeMode;
  language: AppLanguage;
  profileImageUri: string | null;
  webSidebarCollapsed: boolean;
  notificationQueue: UINotification[];
  notificationHistory: UINotification[];
  notificationCenterOpen: boolean;
  setThemeMode: (mode: ThemeMode) => void;
  setLanguage: (language: AppLanguage) => void;
  setProfileImageUri: (uri: string | null) => void;
  toggleWebSidebarCollapsed: () => void;
  enqueueNotification: (notification: Omit<UINotification, "createdAt" | "read">) => void;
  dismissNotification: () => void;
  openNotificationCenter: () => void;
  closeNotificationCenter: () => void;
  resetNotifications: () => void;
};

export const useUIStore = create<UIState>((set) => ({
  themeMode: "system",
  language: "es",
  profileImageUri: null,
  webSidebarCollapsed: false,
  notificationQueue: [],
  notificationHistory: [],
  notificationCenterOpen: false,
  setThemeMode: (themeMode) => set({ themeMode }),
  setLanguage: (language) => set({ language }),
  setProfileImageUri: (profileImageUri) => set({ profileImageUri }),
  toggleWebSidebarCollapsed: () =>
    set((state) => ({ webSidebarCollapsed: !state.webSidebarCollapsed })),
  enqueueNotification: (notification) =>
    set((state) => {
      if (
        state.notificationQueue.some((item) => item.id === notification.id) ||
        state.notificationHistory.some((item) => item.id === notification.id)
      ) {
        return state;
      }

      const nextNotification: UINotification = {
        ...notification,
        createdAt: new Date().toISOString(),
        read: false,
      };

      return {
        notificationQueue: [...state.notificationQueue, nextNotification],
        notificationHistory: [nextNotification, ...state.notificationHistory].slice(0, 20),
      };
    }),
  dismissNotification: () =>
    set((state) => ({
      notificationQueue: state.notificationQueue.slice(1),
    })),
  openNotificationCenter: () =>
    set((state) => ({
      notificationCenterOpen: true,
      notificationHistory: state.notificationHistory.map((item) => ({ ...item, read: true })),
    })),
  closeNotificationCenter: () => set({ notificationCenterOpen: false }),
  resetNotifications: () =>
    set({
      notificationQueue: [],
      notificationHistory: [],
      notificationCenterOpen: false,
    }),
}));
