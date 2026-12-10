import { redirect } from "next/navigation";

import { PageHeader } from "@/components/layout/page-header";
import { RetailSalesManager } from "@/features/finance/retail-sales-manager";
import { hasTenantCapability, tenantHomePath } from "@/lib/auth/authorization";
import { requireTenantSession } from "@/lib/auth/session";
import { todayInTimezone } from "@/lib/date";

const SALE_ID =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export default async function RetailSalesPage({
  searchParams,
}: {
  searchParams?: Promise<{ sale?: string | string[] }>;
}) {
  const session = await requireTenantSession();
  if (!hasTenantCapability(session, "retail.view", "finance")) {
    redirect(tenantHomePath(session));
  }
  const requested = searchParams ? (await searchParams).sale : undefined;
  const saleId = Array.isArray(requested) ? requested[0] : requested;
  const initialSaleId = saleId && SALE_ID.test(saleId) ? saleId : "";

  return (
    <section aria-labelledby="retail-sales-title">
      <PageHeader compact title="Retail sales" titleId="retail-sales-title" />
      <RetailSalesManager
        canApprove={session.permissions.includes("retail.approve")}
        canCreate={session.permissions.includes("retail.create")}
        canSubmit={session.permissions.includes("retail.submit")}
        canUpdate={session.permissions.includes("retail.update")}
        canViewReceipts={hasTenantCapability(
          session,
          "receipts.view",
          "finance",
        )}
        canVoid={session.permissions.includes("retail.void")}
        currency={session.gym?.currency ?? "THB"}
        defaultDate={todayInTimezone(session.gym?.timezone ?? "UTC")}
        initialSaleId={initialSaleId}
      />
    </section>
  );
}
