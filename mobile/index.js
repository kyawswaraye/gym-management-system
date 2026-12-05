import "react-native-gesture-handler";
import { AppRegistry } from "react-native";

import App from "./App";
import { name as appName } from "./app.json";

try {
  const { getMessaging } = require("@react-native-firebase/messaging");
  if (typeof getMessaging !== "function") {
    throw new Error("Firebase messaging is unavailable.");
  }
  // Notification payloads are shown by the OS while the app is backgrounded
  // or closed. This handler only keeps data messages from crashing the process.
  getMessaging().setBackgroundMessageHandler(async () => undefined);
} catch {
  // Firebase credentials are supplied outside the repository.
}

AppRegistry.registerComponent(appName, () => App);
