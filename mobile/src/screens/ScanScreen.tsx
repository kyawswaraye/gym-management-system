import { useTx } from "../i18n/useTx";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useState } from "react";

import { useMemberApi, useOnline } from "../app/providers";
import { formatGymDateTime } from "../dates/gymLocal";
import { useGymTimezone } from "../dates/useGymTimezone";
import { queryKeys } from "../query/keys";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { Screen } from "../ui/Screen";
import { ErrorState, LoadingState } from "../ui/StateView";
import { Text } from "../ui/Text";
import { colors } from "../ui/theme";

export function ScanScreen() {
  const tx = useTx();
  const api = useMemberApi();
  const online = useOnline();
  const queryClient = useQueryClient();
  const timeZone = useGymTimezone();
  const [result, setResult] = useState<string | null>(null);
  const [checkingOut, setCheckingOut] = useState(false);
  const dashboard = useQuery({
    queryKey: queryKeys.dashboard,
    queryFn: () => api.dashboard(),
  });
  const summary = dashboard.data?.check_in_summary;
  const statusReady = Boolean(summary?.available);
  const openVisitId = statusReady ? (summary?.open_check_in_id ?? null) : null;
  const checkedIn = Boolean(
    statusReady && summary?.currently_checked_in && openVisitId,
  );

  const refreshVisit = useCallback(async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.dashboard }),
      queryClient.invalidateQueries({ queryKey: queryKeys.checkIns }),
    ]);
  }, [queryClient]);

  async function checkOut() {
    if (!openVisitId || checkingOut) {
      return;
    }
    setCheckingOut(true);
    setResult(null);
    try {
      const visit = await api.checkOut(openVisitId);
      setResult(
        tx("Checked out at {time}.", {
          time: formatGymDateTime(
            visit.check_out_at ?? visit.check_in_at,
            timeZone,
          ),
        }),
      );
      await refreshVisit();
    } catch (error) {
      setResult(
        error instanceof Error ? tx(error.message) : tx("Check-out failed."),
      );
    } finally {
      setCheckingOut(false);
    }
  }

  return (
    <Screen title={tx("Check in")}>
      {dashboard.isLoading ? (
        <LoadingState label={tx("Loading check-in status")} />
      ) : null}
      {dashboard.isError && !dashboard.data ? (
        <ErrorState
          error={dashboard.error}
          offline={!online}
          onRetry={() => {
            void dashboard.refetch();
          }}
        />
      ) : null}
      {dashboard.data && !statusReady ? (
        <Text accessibilityRole="alert" style={{ color: colors.muted }}>
          {tx("Check-in status is unavailable.")}
        </Text>
      ) : null}
      {statusReady ? (
        <Text style={{ color: colors.muted }}>
          {checkedIn
            ? tx("The front desk checked you in.")
            : tx("Check in at the front desk.")}
        </Text>
      ) : null}
      {!online ? (
        <Text accessibilityRole="alert" style={{ color: colors.muted }}>
          {tx("You are offline, so check-out cannot be sent.")}
        </Text>
      ) : null}
      {checkedIn ? (
        <Card>
          <Text style={{ fontWeight: "700" }}>{tx("You are checked in.")}</Text>
          <Text style={{ color: colors.muted }}>
            {tx(
              "Check out when you leave. If you forget, yesterday's open visit closes automatically when you check in again the next gym day.",
            )}
          </Text>
          <Button
            label={checkingOut ? tx("Checking out…") : tx("Check out")}
            hint={tx("Closes your open gym visit")}
            disabled={!online || checkingOut}
            onPress={() => {
              void checkOut();
            }}
          />
        </Card>
      ) : statusReady ? (
        <Card>
          <Text style={{ fontWeight: "700" }}>
            {tx("You are not checked in.")}
          </Text>
          <Text style={{ color: colors.muted }}>
            {tx(
              "Ask the front desk to check you in. After that, you can check out here.",
            )}
          </Text>
        </Card>
      ) : null}
      {result ? (
        <Card>
          <Text accessibilityLiveRegion="polite" accessibilityRole="alert">
            {result}
          </Text>
        </Card>
      ) : null}
    </Screen>
  );
}
