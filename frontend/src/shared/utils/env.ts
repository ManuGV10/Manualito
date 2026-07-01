import Constants from "expo-constants";
import { Platform } from "react-native";

const stripTrailingSlashes = (value: string) => value.replace(/\/+$/, "");

const getExpoHost = () => {
  const hostFromExpoGo = Constants.expoGoConfig?.debuggerHost;
  if (hostFromExpoGo) {
    return hostFromExpoGo.split(":")[0];
  }

  const hostUri = Constants.expoConfig?.hostUri;
  if (hostUri) {
    return hostUri.split(":")[0];
  }

  return null;
};

const getDefaultApiUrl = () => {
  if (Platform.OS === "web") {
    return "http://localhost:8000";
  }

  const expoHost = getExpoHost();
  if (expoHost) {
    return `http://${expoHost}:8000`;
  }

  return "http://localhost:8000";
};

export const API_URL = stripTrailingSlashes(
  process.env.EXPO_PUBLIC_API_URL || getDefaultApiUrl(),
);
