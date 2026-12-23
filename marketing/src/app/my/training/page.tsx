import { t } from "@/lib/copy";
import { pageMetadata } from "@/lib/seo";
import { TrainingView } from "@/views/pages";

const text = t("my");

export const metadata = pageMetadata("my", "/training", text.trainingTitle, text.trainingDescription);

export default function Page() {
  return <TrainingView locale="my" />;
}
