import Image from "next/image";
import Link from "next/link";

import { t } from "@/lib/copy";
import { localePath, type Locale } from "@/lib/site";

export function HomeView({ locale }: { locale: Locale }) {
  const text = t(locale);
  const href = (path: string) => localePath(locale, path);

  return (
    <main id="main">
      <section className="hero">
        <Image className="hero-photo" src="/images/hero-floor.jpg" alt={text.photoHero} fill priority sizes="100vw" />
        <div className="hero-inner">
          <div className="hero-copy">
            <p className="kicker">{text.heroKicker}</p>
            <h1>{text.heroTitle}</h1>
            <p className="lead">{text.heroLead}</p>
            <div className="actions">
              <Link className="btn btn-teal" href={href("/pricing")}>{text.pricing}</Link>
              <Link className="btn btn-line" href={href("/about")}>{text.about}</Link>
            </div>
            <div className="pay">
              <Link href={`${href("/pricing")}#monthly`}><strong>{text.monthly}</strong><span>{text.monthlyHint}</span></Link>
              <Link href={`${href("/pricing")}#yearly`}><strong>{text.yearly}</strong><span>{text.yearlyHint}</span></Link>
              <Link href={`${href("/pricing")}#lifetime`}><strong>{text.lifetime}</strong><span>{text.lifetimeHint}</span></Link>
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="wrap">
          <div className="section-head">
            <p className="kicker">{text.featuresKicker}</p>
            <h2>{text.featuresTitle}</h2>
          </div>
          <div className="cards">
            {text.features.map((item, index) => (
              <article className="card" key={item.title}>
                <b>{String(index + 1).padStart(2, "0")}</b>
                <h3>{item.title}</h3>
                <p>{item.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap split">
          <Image src="/images/reception.jpg" alt={text.photoReception} width={1280} height={720} />
          <div className="prose">
            <p className="kicker">{text.deskKicker}</p>
            <h2>{text.deskTitle}</h2>
            <p>{text.deskLead}</p>
            <p><Link className="btn btn-line" href={href("/product")}>{text.allFeatures}</Link></p>
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="band">
            <div className="section-head">
              <p className="kicker">{text.plansKicker}</p>
              <h2>{text.plansTitle}</h2>
              <p>{text.plansLead}</p>
            </div>
            <div className="prices">
              <article className="price">
                <span className="term">{text.monthly}</span>
                <h3>{text.perMonth}</h3>
                <p>{text.monthlyBody}</p>
                <Link className="btn btn-line" href={`${href("/pricing")}#monthly`}>{text.monthlyFee}</Link>
              </article>
              <article className="price featured">
                <span className="term">{text.yearly}</span>
                <h3>{text.perYear}</h3>
                <p>{text.yearlyBody}</p>
                <Link className="btn btn-teal" href={`${href("/pricing")}#yearly`}>{text.yearlyFee}</Link>
              </article>
              <article className="price">
                <span className="term">{text.lifetime}</span>
                <h3>{text.once}</h3>
                <p>{text.lifetimeBody}</p>
                <Link className="btn btn-line" href={`${href("/pricing")}#lifetime`}>{text.lifetimeFee}</Link>
              </article>
            </div>
            <p style={{ marginTop: "1.2rem" }}>
              <Link className="btn btn-line" href={href("/assistant")}>{text.assistantCta}</Link>
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
