import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { TrainingView } from "@/views/pages";

const text = t("en");

export const metadata = pageMetadata("en", "/training", text.trainingTitle, text.trainingDescription);

export default function Page() {
  return <TrainingView locale="en" />;
}
