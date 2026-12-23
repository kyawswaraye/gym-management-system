import type { NativeStackScreenProps } from "@react-navigation/native-stack";

import { useTx } from "../i18n/useTx";
import type { AccountStackParamList } from "../navigation/types";
import { Card } from "../ui/Card";
import { NestedScreen } from "../ui/NestedScreen";
import { Text } from "../ui/Text";

type Props = NativeStackScreenProps<AccountStackParamList, "Legal">;

const copy = {
  privacy: {
    title: "Privacy",
    body: "GymPilot MM signs you in to one linked membership, shows your profile, membership, payments, check-ins, packages, and schedule, and lets you check out after the front desk checks you in. The camera is used only when you choose a profile photo. Push is optional. The app does not include advertising or an analytics SDK. Refresh credentials stay in the device keystore. Access credentials stay in memory for the current session.",
  },
  terms: {
    title: "Terms",
    body: "Use of this app follows your gym membership. Schedules, prices, remaining sessions, and check-in results come from the gym. A denied camera or notification permission does not remove the rest of the app. Signing out revokes this phone's session.",
  },
} as const;

export function LegalScreen({ route }: Props) {
  const tx = useTx();
  const document = copy[route.params.document];
  return (
    <NestedScreen title={document.title}>
      <Card>
        <Text>{tx(document.body)}</Text>
      </Card>
    </NestedScreen>
  );
}
