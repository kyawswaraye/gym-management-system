import { Platform } from "react-native";

export type PushPermission = "granted" | "denied" | "unavailable";

type MessagingModule = {
  getMessaging(): {
    requestPermission(): Promise<number>;
    getToken(): Promise<string>;
  };
  AuthorizationStatus: { AUTHORIZED: number; PROVISIONAL: number };
};

export async function readPushToken(
  loadMessaging: () => MessagingModule = loadFirebaseMessaging,
): Promise<{ permission: PushPermission; token: string | null }> {
  let messaging: MessagingModule;
  try {
    messaging = loadMessaging();
  } catch {
    return { permission: "unavailable", token: null };
  }
  try {
    const instance = messaging.getMessaging();
    const status = await instance.requestPermission();
    const granted =
      status === messaging.AuthorizationStatus.AUTHORIZED ||
      status === messaging.AuthorizationStatus.PROVISIONAL;
    if (!granted) {
      return { permission: "denied", token: null };
    }
    const token = await instance.getToken();
    if (!token) {
      return { permission: "denied", token: null };
    }
    return { permission: "granted", token };
  } catch {
    return { permission: "unavailable", token: null };
  }
}

export function currentPlatform(): "ANDROID" | "IOS" {
  return Platform.OS === "ios" ? "IOS" : "ANDROID";
}

function loadFirebaseMessaging(): MessagingModule {
  const loaded = require("@react-native-firebase/messaging") as MessagingModule;
  if (typeof loaded.getMessaging !== "function") {
    throw new Error("Firebase messaging is unavailable.");
  }
  return loaded;
}
