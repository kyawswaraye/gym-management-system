import Image from "next/image";
import Link from "next/link";

import { t } from "@/lib/copy";
import { localePath, MAIL, SITE_URL, type Locale } from "@/lib/site";

export function SiteFooter({ locale }: { locale: Locale }) {
  const text = t(locale);
  const href = (path: string) => localePath(locale, path);

  return (
    <footer className="footer">
      <div className="wrap footer-grid">
        <div>
          <Link className="brand" href={href("/")}>
            <Image src="/images/gympilot-mark.png" alt="" width={42} height={42} />
            <span>
              GymPilot <em>MM</em>
            </span>
          </Link>
          <p>{text.blurb}</p>
        </div>
        <div>
          <h2>{text.product}</h2>
          <ul>
            <li><Link href={href("/product")}>{text.overview}</Link></li>
            <li><Link href={href("/front-desk")}>{text.desk}</Link></li>
            <li><Link href={href("/training")}>{text.training}</Link></li>
            <li><Link href={href("/member-app")}>{text.app}</Link></li>
            <li><Link href={href("/assistant")}>{text.assistant}</Link></li>
          </ul>
        </div>
        <div>
          <h2>{text.about}</h2>
          <ul>
            <li><Link href={href("/about")}>{text.about}</Link></li>
            <li><Link href={href("/pricing")}>{text.pricing}</Link></li>
            <li><Link href={href("/faq")}>{text.faq}</Link></li>
            <li><Link href={href("/contact")}>{text.contact}</Link></li>
          </ul>
        </div>
        <div>
          <h2>{text.office}</h2>
          <ul>
            <li>{text.address}</li>
            <li><a href={`mailto:${MAIL}`}>{MAIL}</a></li>
            <li><a href={SITE_URL}>gympilotmm.com</a></li>
          </ul>
        </div>
      </div>
      <p className="legal">{text.rights}</p>
    </footer>
  );
}
