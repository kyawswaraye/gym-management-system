import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";

import { t } from "@/lib/copy";
import { localePath, type Locale } from "@/lib/site";

export function PageBanner({
  locale,
  current,
  kicker,
  title,
  lead,
  photo,
  photoAlt,
  children,
}: {
  locale: Locale;
  current: string;
  kicker?: string;
  title: string;
  lead?: string;
  photo: string;
  photoAlt: string;
  children?: ReactNode;
}) {
  const text = t(locale);
  return (
    <section className="page-hero">
      <Image className="page-hero-photo" src={photo} alt={photoAlt} fill priority sizes="100vw" />
      <div className="wrap page-hero-inner">
        <p className="crumbs">
          <Link href={localePath(locale, "/")}>{text.home}</Link> · <span>{current}</span>
        </p>
        {kicker ? <p className="kicker">{kicker}</p> : null}
        <h1>{title}</h1>
        {lead ? <p className="lead">{lead}</p> : null}
        {children}
      </div>
    </section>
  );
}
