"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { t } from "@/lib/copy";
import { localePath, switchLocalePath, type Locale } from "@/lib/site";

export function SiteHeader({ locale }: { locale: Locale }) {
  const text = t(locale);
  const pathname = usePathname() || "/";
  const [open, setOpen] = useState(false);
  const [productOpen, setProductOpen] = useState(false);
  const href = (path: string) => localePath(locale, path);
  const current = (path: string) => {
    const target = href(path);
    return pathname === target ? "is-current" : "";
  };
  const productOn = ["/product", "/front-desk", "/training", "/member-app", "/assistant"].some(
    (path) => pathname === href(path),
  );

  return (
    <header className="site-header">
      <a className="skip" href="#main">
        {text.skip}
      </a>
      <div className="nav">
        <Link className="brand" href={href("/")}>
          <Image src="/images/gympilot-mark.png" alt="" width={42} height={42} />
          <span>
            GymPilot <em>MM</em>
          </span>
        </Link>
        <button
          className="nav-toggle"
          type="button"
          aria-expanded={open}
          aria-label={text.menu}
          onClick={() => setOpen((value) => !value)}
        >
          <i />
          <i />
        </button>
        <nav className={`nav-links${open ? " is-open" : ""}`}>
          <div className={`menu${productOpen ? " is-open" : ""}`}>
            <button
              type="button"
              className={productOn ? "is-current" : ""}
              aria-expanded={productOpen}
              onClick={() => setProductOpen((value) => !value)}
            >
              {text.product} <span aria-hidden="true">▾</span>
            </button>
            <div className="menu-panel">
              <Link className={current("/product")} href={href("/product")}>
                {text.overview}
              </Link>
              <Link className={current("/front-desk")} href={href("/front-desk")}>
                {text.desk}
              </Link>
              <Link className={current("/training")} href={href("/training")}>
                {text.training}
              </Link>
              <Link className={current("/member-app")} href={href("/member-app")}>
                {text.app}
              </Link>
              <Link className={current("/assistant")} href={href("/assistant")}>
                {text.assistant}
              </Link>
            </div>
          </div>
          <Link className={current("/pricing")} href={href("/pricing")}>
            {text.pricing}
          </Link>
          <Link className={current("/about")} href={href("/about")}>
            {text.about}
          </Link>
          <Link className={current("/contact")} href={href("/contact")}>
            {text.contact}
          </Link>
          <Link className="lang" href={switchLocalePath(locale, pathname)} hrefLang={locale === "en" ? "my" : "en"} aria-label={text.langLabel}>
            {text.lang}
          </Link>
          <Link className="nav-cta" href={href("/contact")}>
            {text.talk}
          </Link>
        </nav>
      </div>
    </header>
  );
}
