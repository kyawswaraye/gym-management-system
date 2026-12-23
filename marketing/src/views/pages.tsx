import Image from "next/image";
import Link from "next/link";
import { Suspense } from "react";

import { ContactForm } from "@/components/contact-form";
import { PageBanner } from "@/components/page-banner";
import { t } from "@/lib/copy";
import { localePath, MAIL, SITE_URL, type Locale } from "@/lib/site";

export function ProductView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.product}
        kicker={text.productKicker}
        title={text.productHeading}
        lead={text.productLead}
        photo="/images/owner.jpg"
        photoAlt={text.photoOwner}
      />
      <section className="section">
        <div className="wrap cards">
          {text.productCards.map((item, index) => (
            <article className="card" key={item.title}>
              <b>{String(index + 1).padStart(2, "0")}</b>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      </section>
      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap split">
          <Image src="/images/equipment-detail.jpg" alt={text.photoEquipment} width={1280} height={720} />
          <div className="prose">
            <h2>{text.rolesTitle}</h2>
            <p>{text.rolesLead}</p>
            <p><Link className="btn btn-teal" href={localePath(locale, "/pricing")}>{text.pricing}</Link></p>
          </div>
        </div>
      </section>
    </main>
  );
}

export function DeskView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.desk}
        kicker={text.deskKicker}
        title={text.deskHeading}
        lead={text.deskPageLead}
        photo="/images/reception.jpg"
        photoAlt={text.photoReception}
      />
      <section className="section">
        <div className="wrap split">
          <Image src="/images/reception.jpg" alt={text.photoReception} width={1280} height={720} />
          <ol className="ticks">
            {text.deskSteps.map((item) => (
              <li key={item.title}><strong>{item.title}</strong><span>{item.text}</span></li>
            ))}
          </ol>
        </div>
      </section>
      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap prose">
          <h2>{text.readerTitle}</h2>
          <p>{text.readerLead}</p>
          <p><Link className="btn btn-teal" href={`${localePath(locale, "/contact")}?plan=monthly`}>{text.walkthrough}</Link></p>
        </div>
      </section>
    </main>
  );
}

export function TrainingView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.training}
        kicker={text.training}
        title={text.trainingHeading}
        lead={text.trainingLead}
        photo="/images/training.jpg"
        photoAlt={text.photoTraining}
      />
      <section className="section">
        <div className="wrap split">
          <Image src="/images/training.jpg" alt={text.photoTraining} width={1280} height={720} />
          <div className="cards" style={{ gridTemplateColumns: "1fr" }}>
            {text.trainingCards.map((item, index) => (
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
        <div className="wrap split reverse">
          <div className="prose">
            <h2>{text.classesTitle}</h2>
            <p>{text.classesLead}</p>
            <p><Link className="btn btn-teal" href={localePath(locale, "/member-app")}>{text.seeApp}</Link></p>
          </div>
          <Image src="/images/class-studio.jpg" alt={text.photoClass} width={1280} height={720} />
        </div>
      </section>
    </main>
  );
}

export function MemberAppView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.app}
        kicker={text.app}
        title={text.appHeading}
        lead={text.appLead}
        photo="/images/member.jpg"
        photoAlt={text.photoMember}
      />
      <section className="section">
        <div className="wrap split">
          <Image src="/images/member.jpg" alt={text.photoMember} width={1280} height={720} />
          <div>
            <ul className="ticks">
              {text.appItems.map((item) => (
                <li key={item.title}><strong>{item.title}</strong><span>{item.text}</span></li>
              ))}
            </ul>
            <p style={{ marginTop: "1.2rem" }}>
              <Link className="btn btn-teal" href={localePath(locale, "/pricing")}>{text.included}</Link>
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}

export function AssistantView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.assistant}
        kicker={text.assistantKicker}
        title={text.assistantHeading}
        lead={text.assistantLead}
        photo="/images/equipment-detail.jpg"
        photoAlt={text.photoEquipment}
      >
        <div className="actions">
          <Link className="btn btn-teal" href={localePath(locale, "/pricing")}>{text.twoPrices}</Link>
        </div>
      </PageBanner>
      <section className="section">
        <div className="wrap cards">
          {text.assistantCards.map((item, index) => (
            <article className="card" key={item.title}>
              <b>{String(index + 1).padStart(2, "0")}</b>
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}

export function PricingView({ locale }: { locale: Locale }) {
  const text = t(locale);
  const contact = localePath(locale, "/contact");
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.pricing}
        kicker={text.pricingKicker}
        title={text.pricingHeading}
        lead={text.pricingLead}
        photo="/images/hero-floor.jpg"
        photoAlt={text.photoHero}
      />
      <section className="section">
        <div className="wrap prices">
          <article className="price" id="monthly">
            <span className="term">{text.monthlyFee}</span>
            <h3>{text.everyMonth}</h3>
            <div className="rates">
              <div><span>{text.software}</span><strong>{text.monthlyPrice}</strong></div>
              <div><span>{text.withAssistant}</span><strong>{text.monthlyPriceAlt}</strong></div>
            </div>
            <ul>
              <li>{text.allFeaturesItem}</li>
              <li>{text.memberAppItem}</li>
              <li>{text.bilingualItem}</li>
            </ul>
            <Link className="btn btn-line" href={`${contact}?plan=monthly`}>{text.monthlyPlan}</Link>
          </article>
          <article className="price featured" id="yearly">
            <span className="term">{text.yearlyFee}</span>
            <h3>{text.twelveMonths}</h3>
            <div className="rates">
              <div><span>{text.software}</span><strong>{text.yearlyPrice}</strong></div>
              <div><span>{text.withAssistant}</span><strong>{text.yearlyPriceAlt}</strong></div>
            </div>
            <ul>
              <li>{text.allFeaturesItem}</li>
              <li>{text.oneInvoice}</li>
              <li>{text.memberAppItem}</li>
            </ul>
            <Link className="btn btn-teal" href={`${contact}?plan=yearly`}>{text.yearlyPlan}</Link>
          </article>
          <article className="price" id="lifetime">
            <span className="term">{text.lifetime}</span>
            <h3>{text.noRenewal}</h3>
            <div className="rates">
              <div><span>{text.software}</span><strong>{text.lifetimePrice}</strong></div>
              <div><span>{text.withAssistant}</span><strong>{text.lifetimePriceAlt}</strong></div>
            </div>
            <ul>
              <li>{text.allFeaturesItem}</li>
              <li>{text.noMonthlyBill}</li>
              <li>{text.memberAppItem}</li>
            </ul>
            <Link className="btn btn-line" href={`${contact}?plan=lifetime`}>{text.lifetimePlan}</Link>
          </article>
        </div>
      </section>
      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="section-head">
            <h2>{text.onEveryPlan}</h2>
            <p>{text.assistantNote}</p>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>{text.tableIncluded}</th>
                  <th>{text.monthly}</th>
                  <th>{text.yearly}</th>
                  <th>{text.lifetime}</th>
                </tr>
              </thead>
              <tbody>
                {text.tableRows.map((row) => (
                  <tr key={row[0]}>
                    {row.map((cell) => <td key={cell}>{cell}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </main>
  );
}

export function AboutView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.about}
        title={text.aboutHeading}
        lead={text.aboutLead}
        photo="/images/class-studio.jpg"
        photoAlt={text.photoClass}
      />
      <section className="section">
        <div className="wrap split">
          <Image src="/images/class-studio.jpg" alt={text.photoClass} width={1280} height={720} />
          <div className="prose">
            <h2>{text.aboutProduct}</h2>
            <p>{text.aboutProductLead}</p>
            <p>{text.aboutPlans}</p>
          </div>
        </div>
      </section>
      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="section-head"><h2>{text.whoUses}</h2></div>
          <div className="cards">
            <article className="card"><h3>{text.reception}</h3><p>{text.receptionLead}</p></article>
            <article className="card"><h3>{text.managers}</h3><p>{text.managersLead}</p></article>
            <article className="card"><h3>{text.owners}</h3><p>{text.ownersLead}</p></article>
          </div>
        </div>
      </section>
      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="section-head">
            <h2>{text.office}</h2>
            <p>{MAIL}</p>
          </div>
          <div className="office">
            <article><span>{text.addressLabel}</span><strong>{text.address}</strong></article>
            <article><span>Email</span><a href={`mailto:${MAIL}`}>{MAIL}</a></article>
            <article><span>Website</span><a href={SITE_URL}>gympilotmm.com</a></article>
          </div>
        </div>
      </section>
    </main>
  );
}

export function FaqView({ locale }: { locale: Locale }) {
  const text = t(locale);
  const faqLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: text.faqs.map((item) => ({
      "@type": "Question",
      name: item.q,
      acceptedAnswer: { "@type": "Answer", text: item.a },
    })),
  };

  return (
    <main id="main">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(faqLd) }} />
      <PageBanner
        locale={locale}
        current={text.faq}
        title={text.faqHeading}
        photo="/images/reception.jpg"
        photoAlt={text.photoReception}
      />
      <section className="section">
        <div className="wrap faq">
          {text.faqs.map((item, index) => (
            <details key={item.q} open={index === 0}>
              <summary>{item.q}</summary>
              <p>{item.a}</p>
            </details>
          ))}
        </div>
      </section>
    </main>
  );
}

export function ContactView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main">
      <PageBanner
        locale={locale}
        current={text.contact}
        title={text.contactHeading}
        lead={text.contactLead}
        photo="/images/reception.jpg"
        photoAlt={text.photoReception}
      />
      <section className="wrap contact-grid">
        <div className="office">
          <article><span>{text.addressLabel}</span><strong>{text.address}</strong></article>
          <article><span>Email</span><a href={`mailto:${MAIL}`}>{MAIL}</a></article>
          <article><span>Website</span><a href={SITE_URL}>gympilotmm.com</a></article>
        </div>
        <Suspense fallback={<div className="form" />}>
          <ContactForm locale={locale} />
        </Suspense>
      </section>
    </main>
  );
}

export function NotFoundView({ locale }: { locale: Locale }) {
  const text = t(locale);
  return (
    <main id="main" className="not-found">
      <div className="wrap">
        <h1>{text.notFoundTitle}</h1>
        <p className="lead">{text.notFoundLead}</p>
        <p className="actions">
          <Link className="btn btn-teal" href={localePath(locale, "/")}>{text.backHome}</Link>
        </p>
      </div>
    </main>
  );
}
