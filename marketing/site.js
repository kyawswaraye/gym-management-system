const MAIL = "hello@gympilotmm.com";
const KEY = "gympilot-lang";

const chrome = {
  en: {
    product: "Product",
    overview: "Platform",
    desk: "Front desk",
    training: "Personal training",
    app: "Member app",
    assistant: "Assistant",
    pricing: "Pricing",
    about: "About",
    faq: "FAQ",
    contact: "Contact",
    signin: "Sign in",
    talk: "Book a demo",
    lang: "MM",
    langLabel: "မြန်မာဘာသာသို့ ပြောင်းရန်",
    blurb: "Gym software. Members, check-in, payments, PT.",
    productTitle: "Product",
    company: "Company",
    pages: "Company",
    rights: "© GymPilot MM. All rights reserved.",
    office: "Office",
    address: "Myanmar",
  },
  my: {
    product: "ထုတ်ကုန်",
    overview: "စနစ်",
    desk: "ဧည့်ကြို",
    training: "PT သင်တန်း",
    app: "အဖွဲ့ဝင်အက်ပ်",
    assistant: "လက်ထောက်",
    pricing: "စျေးနှုန်း",
    about: "ကုမ္ပဏီအကြောင်း",
    faq: "မေးခွန်းများ",
    contact: "ဆက်သွယ်ရန်",
    signin: "ဝင်ရန်",
    talk: "ဒီမိုယူရန်",
    lang: "EN",
    langLabel: "Switch to English",
    blurb: "အားကစားခန်းမ ဆော့ဖ်ဝဲ။ အဖွဲ့ဝင်၊ ဝင်မှတ်၊ ငွေ၊ PT။",
    productTitle: "ထုတ်ကုန်",
    company: "ကုမ္ပဏီ",
    pages: "ကုမ္ပဏီ",
    rights: "© GymPilot MM။ မူပိုင်ခွင့်ရှိသည်။",
    office: "ရုံး",
    address: "မြန်မာနိုင်ငံ",
  },
};

const pageTitles = {
  home: { en: "GymPilot MM — Gym software", my: "GymPilot MM — အားကစားခန်းမ ဆော့ဖ်ဝဲ" },
  product: { en: "Product | GymPilot MM", my: "ထုတ်ကုန် | GymPilot MM" },
  desk: { en: "Front desk | GymPilot MM", my: "ရှေ့ကောင်တာ | GymPilot MM" },
  training: { en: "Personal training | GymPilot MM", my: "ကိုယ်ပိုင်လေ့ကျင့်မှု | GymPilot MM" },
  app: { en: "Member app | GymPilot MM", my: "အဖွဲ့ဝင်အက်ပ် | GymPilot MM" },
  pricing: { en: "Pricing | GymPilot MM", my: "စျေးနှုန်း | GymPilot MM" },
  about: { en: "About | GymPilot MM", my: "ကုမ္ပဏီအကြောင်း | GymPilot MM" },
  assistant: { en: "Assistant | GymPilot MM", my: "လက်ထောက် | GymPilot MM" },
  faq: { en: "FAQ | GymPilot MM", my: "မေးခွန်းများ | GymPilot MM" },
  contact: { en: "Contact | GymPilot MM", my: "ဆက်သွယ်ရန် | GymPilot MM" },
};

function current(page, name) {
  return page === name ? "is-current" : "";
}

function header(t, page) {
  const productOn = ["product", "desk", "training", "app", "assistant"].includes(page);
  return `
    <a class="skip" href="#main">Skip to content</a>
    <div class="nav">
      <a class="brand" href="index.html"><img src="media/gympilot-mark.png" alt="" width="42" height="42" /><span>GymPilot <em>MM</em></span></a>
      <button class="nav-toggle" type="button" aria-expanded="false" data-nav-toggle><span class="sr" style="position:absolute;width:1px;height:1px;overflow:hidden">Menu</span><i></i><i></i></button>
      <nav class="nav-links" data-nav-panel>
        <div class="menu">
          <button type="button" class="${productOn ? "is-current" : ""}">${t.product}</button>
          <div class="menu-panel">
            <a class="${current(page, "product")}" href="product.html">${t.overview}</a>
            <a class="${current(page, "desk")}" href="front-desk.html">${t.desk}</a>
            <a class="${current(page, "training")}" href="training.html">${t.training}</a>
            <a class="${current(page, "app")}" href="app.html">${t.app}</a>
            <a class="${current(page, "assistant")}" href="assistant.html">${t.assistant}</a>
          </div>
        </div>
        <a class="${current(page, "pricing")}" href="pricing.html">${t.pricing}</a>
        <a class="${current(page, "about")}" href="about.html">${t.about}</a>
        <a class="${current(page, "contact")}" href="contact.html">${t.contact}</a>
        <button class="lang" type="button" data-lang aria-label="${t.langLabel}">${t.lang}</button>
        <a href="https://app.gympilotmm.com">${t.signin}</a>
        <a class="nav-cta" href="contact.html">${t.talk}</a>
      </nav>
    </div>`;
}

function footer(t) {
  return `
    <div class="wrap footer-grid">
      <div>
        <a class="brand" href="index.html"><img src="media/gympilot-mark.png" alt="" width="42" height="42" /><span>GymPilot <em>MM</em></span></a>
        <p>${t.blurb}</p>
      </div>
      <div>
        <h2>${t.productTitle}</h2>
        <ul>
          <li><a href="product.html">${t.overview}</a></li>
          <li><a href="front-desk.html">${t.desk}</a></li>
          <li><a href="training.html">${t.training}</a></li>
          <li><a href="app.html">${t.app}</a></li>
          <li><a href="assistant.html">${t.assistant}</a></li>
        </ul>
      </div>
      <div>
        <h2>${t.pages}</h2>
        <ul>
          <li><a href="about.html">${t.about}</a></li>
          <li><a href="pricing.html">${t.pricing}</a></li>
          <li><a href="faq.html">${t.faq}</a></li>
          <li><a href="contact.html">${t.contact}</a></li>
        </ul>
      </div>
      <div>
        <h2>${t.office}</h2>
        <ul>
          <li>${t.address}</li>
          <li><a href="mailto:${MAIL}">${MAIL}</a></li>
          <li><a href="https://gympilotmm.com/">gympilotmm.com</a></li>
          <li><a href="https://app.gympilotmm.com">${t.signin}</a></li>
        </ul>
      </div>
    </div>
    <p class="legal">${t.rights}</p>`;
}

function paint(locale) {
  const page = document.body.dataset.page || "home";
  document.body.dataset.locale = locale;
  document.documentElement.lang = locale === "my" ? "my" : "en";
  document.title = (pageTitles[page] || pageTitles.home)[locale];
  const t = chrome[locale];
  const head = document.getElementById("chrome-header");
  const foot = document.getElementById("chrome-footer");
  if (head) head.innerHTML = header(t, page);
  if (foot) foot.innerHTML = footer(t);
  document.querySelectorAll("[data-en]").forEach((node) => {
    const value = node.getAttribute(locale === "my" ? "data-my" : "data-en");
    if (value != null) node.textContent = value;
  });
  document.querySelectorAll("[data-ph-en]").forEach((node) => {
    const value = node.getAttribute(locale === "my" ? "data-ph-my" : "data-ph-en");
    if (value != null) node.setAttribute("placeholder", value);
  });
  localStorage.setItem(KEY, locale);
  bindChrome(locale);
  const params = new URLSearchParams(location.search);
  const plan = params.get("plan");
  const select = document.querySelector("[data-plan]");
  if (select instanceof HTMLSelectElement && ["monthly", "yearly", "lifetime"].includes(plan ?? "")) {
    select.value = plan;
  }
  const assistant = document.querySelector("[data-assistant]");
  if (assistant instanceof HTMLSelectElement && params.get("assistant") === "1") {
    assistant.value = "yes";
  }
}

function bindChrome(locale) {
  document.querySelector("[data-lang]")?.addEventListener("click", () => {
    paint(locale === "my" ? "en" : "my");
  });
  const toggle = document.querySelector("[data-nav-toggle]");
  const panel = document.querySelector("[data-nav-panel]");
  toggle?.addEventListener("click", () => {
    const open = panel?.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
  });
}

document.querySelector("[data-form]")?.addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  if (!(form instanceof HTMLFormElement)) return;
  const data = new FormData(form);
  const locale = document.body.dataset.locale === "my" ? "my" : "en";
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
  const note = form.querySelector("[data-form-note]");
  if (note instanceof HTMLElement) note.hidden = false;
  window.location.href = `mailto:${MAIL}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
});

paint(localStorage.getItem(KEY) === "my" ? "my" : "en");
