"use client";

import { useSearchParams } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";

import { t } from "@/lib/copy";
import { MAIL, type Locale } from "@/lib/site";

export function ContactForm({ locale }: { locale: Locale }) {
  const text = t(locale);
  const params = useSearchParams();
  const initialPlan = useMemo(() => {
    const plan = params.get("plan");
    return plan === "yearly" || plan === "lifetime" ? plan : "monthly";
  }, [params]);
  const initialAssistant = params.get("assistant") === "1" ? "yes" : "no";
  const [sent, setSent] = useState(false);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const gym = String(data.get("gym") ?? "").trim();
    const plan = String(data.get("plan") ?? "");
    const assistant = String(data.get("assistant") ?? "no") === "yes";
    const subject = locale === "en" ? `${plan} plan for ${gym}` : `${gym} — ${plan}`;
    const body = [
      `Name: ${String(data.get("name") ?? "").trim()}`,
      `Gym: ${gym}`,
      `Phone: ${String(data.get("phone") ?? "").trim()}`,
      `Plan: ${plan}`,
      `Assistant: ${assistant ? "yes" : "no"}`,
      "",
      String(data.get("note") ?? "").trim(),
    ].join("\n");
    setSent(true);
    window.location.href = `mailto:${MAIL}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  }

  return (
    <form className="form" onSubmit={onSubmit}>
      <label>
        <span>{text.yourName}</span>
        <input name="name" required autoComplete="name" />
      </label>
      <label>
        <span>{text.gym}</span>
        <input name="gym" required placeholder={text.gymPlaceholder} />
      </label>
      <label>
        <span>{text.phone}</span>
        <input name="phone" required autoComplete="tel" inputMode="tel" placeholder="09" />
      </label>
      <label>
        <span>{text.plan}</span>
        <select name="plan" required defaultValue={initialPlan}>
          <option value="monthly">{text.monthlySoftware}</option>
          <option value="yearly">{text.yearlySoftware}</option>
          <option value="lifetime">{text.lifetime}</option>
        </select>
      </label>
      <label>
        <span>{text.assistantField}</span>
        <select name="assistant" defaultValue={initialAssistant}>
          <option value="no">{text.assistantNo}</option>
          <option value="yes">{text.assistantYes}</option>
        </select>
      </label>
      <label>
        <span>{text.message}</span>
        <textarea name="note" rows={4} placeholder={text.messagePlaceholder} />
      </label>
      <button className="btn btn-teal btn-block" type="submit">
        {text.send}
      </button>
      {sent ? <p className="form-note">{text.mailNote}</p> : null}
    </form>
  );
}
