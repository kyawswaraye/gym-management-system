import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { ProductView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/product", text.productTitle, text.productDescription);

export default function Page() {
  return <ProductView locale="my" />;
}
