import { redirect } from "next/navigation";

import { PageHeader } from "@/components/layout/page-header";
import { CheckInsWorkspace } from "@/features/operations/check-ins-workspace";
import {
  canOpenCheckIns,
  hasPermission,
  tenantHomePath,
} from "@/lib/auth/authorization";
import { requireTenantSession } from "@/lib/auth/session";

export default async function CheckInsPage() {
  const session = await requireTenantSession();
  if (!canOpenCheckIns(session)) {
    redirect(tenantHomePath(session));
  }

  return (
    <section aria-labelledby="check-ins-title">
      <PageHeader
        description="Search a member, record a manual visit, and check that visit out."
        eyebrow="Front desk"
        title="Check-ins"
        titleId="check-ins-title"
      />
      <CheckInsWorkspace
        canCreate={hasPermission(session, "checkins.create")}
        canUpdate={hasPermission(session, "checkins.update")}
        timeZone={session.gym?.timezone ?? "Asia/Yangon"}
      />
    </section>
  );
}
