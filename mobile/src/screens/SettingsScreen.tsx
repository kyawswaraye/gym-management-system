import { LanguageSwitch } from "../i18n/LanguageSwitch";
import { useTx } from "../i18n/useTx";
import { useEffect, useState } from "react";
import type { NativeStackScreenProps } from "@react-navigation/native-stack";
import { Alert, View } from "react-native";

import { useAuth, useMemberApi, useSetLocale } from "../app/providers";
import { createSecureStore } from "../auth/secureStore";
import type { AccountStackParamList } from "../navigation/types";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { MenuRow } from "../ui/MenuRow";
import { NestedScreen } from "../ui/NestedScreen";
import { Text } from "../ui/Text";
import { colors, space } from "../ui/theme";

const store = createSecureStore();

type Props = NativeStackScreenProps<AccountStackParamList, "Settings">;

export function SettingsScreen({ navigation }: Props) {
  const tx = useTx();
  const setLocale = useSetLocale();
  const auth = useAuth();
  const api = useMemberApi();
  const [message, setMessage] = useState<string | null>(null);
  const [biometric, setBiometric] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    void store.getBiometricGate().then((saved) => {
      if (active) setBiometric(saved);
    });
    return () => {
      active = false;
    };
  }, []);

  return (
    <NestedScreen
      accessory={<LanguageSwitch onChange={(value) => void setLocale(value)} />}
      title={tx("Settings")}
    >
      <Card padded={false}>
        <View style={{ paddingHorizontal: space.md }}>
          <MenuRow
            chevron={false}
            hint="Requires biometrics before the saved session can be read"
            label={biometric ? "Biometric lock on" : "Use biometric lock"}
            onPress={() => {
              const next = !biometric;
              void store.setBiometricGate(next).then(() => setBiometric(next));
            }}
          />
        </View>
        <View
          style={{
            borderTopColor: colors.border,
            borderTopWidth: 1,
            paddingHorizontal: space.md,
          }}
        >
          <MenuRow
            hint="Opens push consent for this phone"
            label="Notification consent"
            onPress={() => navigation.navigate("NotificationSettings")}
          />
        </View>
        <View
          style={{
            borderTopColor: colors.border,
            borderTopWidth: 1,
            paddingHorizontal: space.md,
          }}
        >
          <MenuRow
            hint="Opens the privacy details"
            label="Privacy"
            onPress={() =>
              navigation.navigate("Legal", { document: "privacy" })
            }
          />
        </View>
        <View
          style={{
            borderTopColor: colors.border,
            borderTopWidth: 1,
            paddingHorizontal: space.md,
          }}
        >
          <MenuRow
            hint="Opens the terms"
            label="Terms"
            onPress={() => navigation.navigate("Legal", { document: "terms" })}
          />
        </View>
      </Card>
      <Button
        disabled={busy}
        hint="Deletes this phone's login. The gym keeps membership, payment, and check-in records."
        label="Delete login"
        variant="danger"
        onPress={() => {
          Alert.alert(
            tx("Delete this login?"),
            tx(
              "This removes the sign-in on this phone. The gym keeps your membership, payments, and check-ins.",
            ),
            [
              { text: tx("Back"), style: "cancel" },
              {
                text: tx("Delete login"),
                style: "destructive",
                onPress: () => {
                  void (async () => {
                    setBusy(true);
                    setMessage(null);
                    try {
                      await api.deleteLogin();
                      await auth.logout();
                      setMessage(tx("Login deleted."));
                    } catch (error) {
                      setMessage(
                        error instanceof Error
                          ? error.message
                          : tx("This login could not be deleted."),
                      );
                    } finally {
                      setBusy(false);
                    }
                  })();
                },
              },
            ],
          );
        }}
      />
      <Button
        disabled={busy}
        hint="Revokes this session and removes it from the phone"
        label="Sign out"
        variant="danger"
        onPress={async () => {
          setBusy(true);
          try {
            const result = await auth.logout();
            setMessage(
              result.serverConfirmed
                ? tx("Signed out.")
                : tx(
                    "This phone is signed out. The server session could not be confirmed.",
                  ),
            );
          } catch (error) {
            setMessage(
              error instanceof Error ? error.message : tx("Sign out failed."),
            );
          } finally {
            setBusy(false);
          }
        }}
      />
      {message ? (
        <Text accessibilityRole="alert" style={{ color: colors.muted }}>
          {message}
        </Text>
      ) : null}
    </NestedScreen>
  );
}
