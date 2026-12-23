import { MAIL, SITE_URL, type Locale } from "@/lib/site";
import { t } from "@/lib/copy";

export function JsonLd({ locale }: { locale: Locale }) {
  const text = t(locale);
  const data = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "Organization",
        name: "GymPilot MM",
        url: SITE_URL,
        email: MAIL,
        logo: `${SITE_URL}/images/gympilot-mark.png`,
        areaServed: "MM",
      },
      {
        "@type": "WebSite",
        name: "GymPilot MM",
        url: locale === "my" ? `${SITE_URL}/my` : SITE_URL,
        inLanguage: locale === "my" ? "my" : "en",
        description: text.homeDescription,
      },
      {
        "@type": "SoftwareApplication",
        name: "GymPilot",
        applicationCategory: "BusinessApplication",
        operatingSystem: "Web, iOS, Android",
        url: SITE_URL,
        description: text.homeDescription,
        offers: {
          "@type": "AggregateOffer",
          priceCurrency: "MMK",
          offerCount: 3,
        },
      },
    ],
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data) }}
    />
  );
}
