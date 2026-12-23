import { redirect } from "next/navigation";

import { canOpenCheckIns, tenantHomePath } from "@/lib/auth/authorization";
import { requireTenantSession } from "@/lib/auth/session";

export default async function CheckInDisplayPage() {
  const session = await requireTenantSession();
  if (!canOpenCheckIns(session)) {
    redirect(tenantHomePath(session));
  }
  redirect("/check-ins");
}
