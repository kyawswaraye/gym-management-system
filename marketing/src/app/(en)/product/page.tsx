import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { ProductView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/product", text.productTitle, text.productDescription);

export default function Page() {
  return <ProductView locale="en" />;
}
