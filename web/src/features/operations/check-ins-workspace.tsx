import { CheckInsManager } from "@/features/operations/check-ins-manager";

export function CheckInsWorkspace({
  canCreate,
  canUpdate,
  timeZone,
}: {
  canCreate: boolean;
  canUpdate: boolean;
  timeZone: string;
}) {
  return (
    <CheckInsManager
      canCreate={canCreate}
      canUpdate={canUpdate}
      timeZone={timeZone}
    />
  );
}
