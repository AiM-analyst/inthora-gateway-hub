"""Build the Inthora UK and EU website and a Cloudflare Pages upload ZIP."""
import argparse
import json
import shutil
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile
from cms.prepare import prepare

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
UK_ORIGIN = "https://www.inthora.co.uk"
PREVIEW_ORIGIN = "https://inthora-gateway-hub.pages.dev"
PAGES = json.loads((ROOT / "pages.json").read_text())
EU_PAGES = json.loads((ROOT / "pages-eu.json").read_text())
BLOG = json.loads((ROOT / "blog.json").read_text())
NAV = ("how-it-works", "platform", "integrations", "use-cases", "security", "pricing", "faq")
FOOTER = {
    "Product": ("platform", "how-it-works", "integrations", "mcp", "use-cases", "industries", "pricing"),
    "Trust": ("security", "faq"),
    "Company": ("about", "resources", "blog", "contact"),
}
HOME_TITLE = "Enterprise AI Analytics & Governed Text-to-SQL"
ECB_RATE_DATE = "11 December 2026"
ECB_REFERENCE = "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html"
# Rates per euro from the ECB reference snapshot above.
USD_PER_EUR = Decimal("1.0820")
GBP_PER_EUR = Decimal("0.83505")


@dataclass(frozen=True)
class Market:
    label: str
    prefix: str
    language: str
    currency: str
    symbol: str
    origin: str
    home_description: str
    pages: dict

    def path(self, slug=""):
        return f"{self.prefix}/{slug}/" if slug else f"{self.prefix}/"

    def canonical(self, slug=""):
        return self.origin + self.path(slug)


def nav_link(slug, current, market):
    active = ' aria-current="page"' if slug == current else ""
    label = "Security & trust" if slug == "security" else market.pages[slug][0]
    return f'<a href="{market.path(slug)}"{active}>{escape(label)}</a>'


def region_selector(slug, market, markets):
    links = []
    for region in markets:
        selected = ' aria-current="true"' if region == market else ""
        destination = region.path("" if slug == "404" else slug)
        name = "United Kingdom" if region.label == "UK" else "European Union"
        href = f'{destination}?market={region.label.lower()}'
        links.append(f'<a href="{href}" data-market-link="{region.label.lower()}" aria-label="{name}"{selected}>{region.label}</a>')
    return '<nav class="region-selector" aria-label="Website region">' + "".join(links) + "</nav>"


def email_link(subject, label):
    return f'<a class="button contact-link" href="mailto:help@inthora.com?subject={quote(subject)}">{escape(label)} ↗</a>'


def layout(slug, title, description, content, market, markets, preview):
    canonical = market.canonical(slug)
    is_article = slug.startswith("blog/") or slug == "how-governed-text-to-sql-works"
    publisher = {
        "@type": "Organization",
        "name": "Inthora",
        "legalName": "EWall Solutions Pvt. Ltd.",
        "logo": market.origin + "/assets/brand-icon.png",
        "url": market.canonical(),
    }
    metadata = [{
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": f"Inthora {market.label}",
        "url": market.canonical(),
        "inLanguage": market.language,
        "publisher": publisher,
    }]
    if slug and slug != "404":
        crumbs = [("Home", market.canonical())]
        if slug.startswith("blog/"):
            crumbs.append(("Blog", market.canonical("blog")))
        crumbs.append((market.pages[slug][0], canonical))
        metadata.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": position, "name": name, "item": url}
            for position, (name, url) in enumerate(crumbs, 1)
        ]})
    if is_article:
        metadata.append({
            "@context": "https://schema.org", "@type": "BlogPosting" if slug.startswith("blog/") else "Article",
            "headline": title, "description": description, "inLanguage": market.language,
            "mainEntityOfPage": canonical, "publisher": publisher, "author": publisher,
        })
        if slug in BLOG:
            metadata[-1]["datePublished"] = "2026-12-14"
    full_title = escape(f"{title} | Inthora {market.label}")
    desc = escape(description, quote=True)
    brand = f'<a class="brand" href="{market.path()}" aria-label="Inthora {market.label} home"><span class="mark" aria-hidden="true">I</span><span>inthora</span></a>'
    robots = '<meta name="robots" content="noindex, follow">' if preview or slug == "404" else '<meta name="robots" content="index, follow, max-image-preview:large">'
    schema = "" if slug == "404" else '<script type="application/ld+json">' + json.dumps(metadata, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
    canonical_tag = f'<link rel="canonical" href="{canonical}">' if slug != "404" else ""
    alternates = ""
    if slug != "404":
        alternates = "\n".join(
            f'<link rel="alternate" hreflang="{region.language}" href="{region.canonical(slug)}">'
            for region in markets
        )
    og_locale = '<meta property="og:locale" content="en_GB">' if market.label == "UK" else ""
    contact = market.path("contact")
    footer_columns = "".join(
        f'<div><h2>{group}</h2>{"".join(nav_link(item, slug, market) for item in items)}</div>'
        for group, items in FOOTER.items()
    )
    cta = (
        '<section class="cta"><div class="wrap"><h2>Bring a question to your demo.</h2>'
        f'<a class="button nav-cta" href="{contact}">Request a demo <span aria-hidden="true">↗</span></a></div></section>'
        if slug not in {"contact", "404"} else ""
    )
    return f"""<!doctype html>
<html lang="{market.language}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title><meta name="description" content="{desc}">
{canonical_tag}{robots}{alternates}
<meta property="og:type" content="{'article' if is_article else 'website'}">
<meta property="og:title" content="{full_title}"><meta property="og:description" content="{desc}">
{og_locale}<meta property="og:site_name" content="Inthora">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{market.origin}/assets/brand-icon.png">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#f7f8f6">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/brand-icon.png">
<link rel="preload" href="/assets/fonts/newsreader-var-latin.woff2" as="font" type="font/woff2" crossorigin>
<script src="/assets/motion.js"></script>
<link rel="stylesheet" href="/assets/site.css">
<script defer src="/assets/site.js"></script>{schema}
</head><body>
<a class="skip" href="#main">Skip to main content</a>
<header class="header"><div class="wrap">{brand}
<nav class="main-nav" aria-label="Main navigation">{''.join(nav_link(item, slug, market) for item in NAV)}</nav>
<div class="header-actions"><a class="button nav-cta" href="{contact}">Request a demo <span aria-hidden="true">↗</span></a></div>
</div></header>
<main id="main">{content}</main>{cta}
<footer class="footer"><div class="wrap"><div>{brand}<p>A product of EWall Solutions Pvt. Ltd.</p>
<p><a href="mailto:help@inthora.com">help@inthora.com</a></p>
<a class="product-hunt" href="https://www.producthunt.com/products/inthora?utm_source=badge-featured&amp;utm_medium=badge&amp;utm_campaign=badge-inthora" target="_blank" rel="noopener noreferrer">
  <img src="/assets/images/product-hunt.svg" width="250" height="54" alt="Inthora on Product Hunt" loading="lazy">
</a></div>
<nav aria-label="Footer navigation">{footer_columns}</nav>
</div><div class="wrap footer-base">
<p>© 2026 EWall Solutions Pvt. Ltd.</p>
<div class="footer-region">{region_selector(slug, market, markets)}</div>
<button class="motion-toggle" type="button" aria-pressed="false" hidden>Animations <span aria-hidden="true" data-motion-state>Off</span></button>
</div></footer>
</body></html>
"""


def render_page(slug, data, market):
    label, title, description, sections, related = data
    email_ctas = {
        "Product demo": (f"Inthora {market.label} demo enquiry", "Email a demo enquiry"),
        "Pilot and pricing": (f"Inthora {market.label} pilot and pricing", "Email a pilot or pricing enquiry"),
        "Security review": (f"Inthora {market.label} security review", "Email a security enquiry"),
    }
    content = []
    if slug.startswith("blog/"):
        content.append('<p>By Inthora · <time datetime="2026-12-14">14 December 2026</time></p>')
    if slug == "blog":
        content.extend(f'<section><h2>{nav_link(item, slug, market)}</h2><p>{escape(market.pages[item][2])}</p></section>' for item in BLOG)
    for heading, paragraph in sections:
        link = email_link(*email_ctas[heading]) if slug == "contact" else ""
        anchor = ' id="security-review"' if slug == "contact" and heading == "Security review" else ""
        if slug == "use-cases":
            anchor = f' id="{heading.lower().replace(" ", "-")}"'
        if slug == "faq":
            component = f'<details class="faq-item"><summary>{escape(heading)}</summary><p>{escape(paragraph)}</p></details>'
        else:
            component = f'<section{anchor}><h2>{escape(heading)}</h2><p>{escape(paragraph)}</p>{link}</section>'
        content.append(component)
    links = "".join(f"<li>{nav_link(item, slug, market)}</li>" for item in related)
    return f"""
<section class="subhead subhead-{slug}"><div class="wrap">
<nav class="breadcrumb" aria-label="Breadcrumb"><a href="{market.path()}">Home</a> <span aria-hidden="true">/</span> {f'{nav_link("blog", slug, market)} <span aria-hidden="true">/</span> ' if slug.startswith('blog/') else ''}<span aria-current="page">{escape(label)}</span></nav>
<h1>{escape(title)}</h1><p class="lede">{escape(description)}</p>
</div></section>
<div class="wrap section pagegrid pagegrid-{slug}">
<article class="content">{''.join(content)}</article>
<aside class="related" aria-labelledby="related"><h2 id="related">Related pages</h2><ul>{links}</ul></aside>
</div>"""


def pricing_page(market, heading):
    rate = (GBP_PER_EUR if market.currency == "GBP" else Decimal("1")) / USD_PER_EUR

    def equivalent(usd):
        return (Decimal(usd) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def money(value):
        return f"{market.symbol}{value:,.2f}"

    tiers = (
        ("Team", "user", "For one team getting started with self-service analytics.", 399, 3990, [
            "Inthora-managed cloud",
            "2 connected data sources and 3 workspaces",
            "Web and Slack delivery",
            "Read-only controls, data masking, audit and OIDC single sign-on",
            "Email support with a two-business-day response",
        ]),
        ("Business", "chart", "For organisations rolling out analytics across teams.", 1199, 11990, [
            "Inthora-managed cloud",
            "10 connected data sources and unlimited workspaces",
            "All supported channels, including Teams, API and embedded delivery",
            "MCP server, advanced data policies, role controls, SCIM and audit export",
            "Model routing, fallback and cost tracking",
            "Priority support with a one-business-day response and onboarding",
        ]),
        ("Enterprise", "shield", "For organisations with custom hosting or governance requirements.", None, 30000, [
            "Unlimited data sources and multiple instances",
            "Self-hosted, with air-gapped and local model options",
            "Data processing agreements, service-level agreements and security review support",
            "Custom rules for how data may be accessed and processed",
            "Dedicated success engineer and procurement support",
        ]),
    )
    plans = []
    for name, icon, hook, monthly_usd, annual_usd, features in tiers:
        annual = equivalent(annual_usd)
        if monthly_usd is None:
            price = f'<div class="plan-price"><strong>Custom</strong></div><p>From {money(annual)} per year, on an annual contract.</p>'
            cta = email_link(f"Inthora {market.label} Enterprise pricing", "Discuss Enterprise")
        else:
            monthly = equivalent(monthly_usd)
            savings = monthly * 12 - annual
            price = (
                f'<div class="plan-price" aria-live="polite">'
                f'<span data-term-price="monthly"><strong>{money(monthly)}</strong> / month</span>'
                f'<span data-term-price="annual" hidden><strong>{money(annual)}</strong> / year</span>'
                f'</div><p data-term-note="monthly">Or {money(annual)} per year.</p>'
                f'<p data-term-note="annual" hidden>About {money(savings)} less than 12 monthly payments.</p>'
                f'<p class="plan-hours" data-monthly="{monthly}" data-annual="{annual}" aria-live="polite" hidden></p>'
            )
            cta = email_link(f"Inthora {market.label} 30-day {name} trial", "Request a 30-day trial")
        feature_list = "".join(f"<li>{escape(item)}</li>" for item in features)
        plans.append(
            f'<article class="plan-card">{ui_icon(icon)}<h3>{name}</h3><p>{hook}</p>'
            f'{price}<ul>{feature_list}</ul>{cta}</article>'
        )
    billing_questions = [
        ("How much does AI model usage cost?", "You connect your own model credentials. Your AI provider charges for inference under its own rates and terms."),
        ("How does the 30-day trial work?", "You can request a Business workspace on Inthora’s managed cloud for 30 days. Queries to connected databases are live and read-only. Ask about a self-hosted evaluation if you need Enterprise."),
        ("What counts as a data source?", "A connected database or an uploaded collection of files counts as one source. Several workspaces can use the same source without counting it again."),
        ("Can I upgrade or cancel?", "You can upgrade with prorated billing. Monthly plans end at the close of the billing cycle after cancellation. Annual plans run for the agreed term."),
        ("Which plans can I host myself?", "Enterprise offers self-hosting in your environment. Inthora hosts the Team and Business plans."),
        ("How are prices and taxes calculated?", f"The {market.currency} amounts are estimates converted from Inthora’s USD prices and exclude applicable taxes. Ask Inthora to confirm billing currency, rates and taxes for your billing country."),
    ]
    faqs = "".join(
        f'<details class="faq-item"><summary>{escape(question)}</summary><p>{escape(answer)}</p></details>'
        for question, answer in billing_questions
    )
    template = (ROOT / "static" / "pricing.html").read_text()
    return template.format(
        heading=escape(heading), home=market.path(), security=market.path("security"),
        currency=market.currency, rate_date=ECB_RATE_DATE, rate_source=ECB_REFERENCE,
        analyst_default=50 if market.currency == "GBP" else 60,
        plans="".join(plans), faqs=faqs,
    ) + (
        f'<section class="cta"><div class="wrap"><h2>What does your reporting queue cost?</h2>'
        f'<a class="button" href="{market.path()}#queue-cost">Use the cost calculator <span aria-hidden="true">↗</span></a></div></section>'
    )


def ui_icon(name):
    return f'<svg class="ui-icon" aria-hidden="true" viewBox="0 0 24 24"><use href="/assets/images/ui-icons.svg#i-{name}"></use></svg>'


def homepage(market):
    before = [
        ("question", "Question", "A team needs a business answer."),
        ("ticket", "Ticket", "Someone logs the request and explains what they need."),
        ("user", "Analyst", "An analyst picks it up and checks the requirements."),
        ("code", "SQL", "The analyst writes and runs the query."),
        ("table", "Spreadsheet", "The results are prepared and shared."),
        ("clock", "Meeting", "The team reviews the figures and asks follow-ups."),
        ("chart", "Decision", "The team acts on the answer."),
    ]
    after = [
        ("question", "Question", "Ask in plain English using approved data."),
        ("sparkle", "Answer", "Inthora runs a checked, read-only query."),
        ("chart", "Chart", "Review the answer and its supporting data."),
        ("check", "Decision", "Use the evidence to decide what to do next."),
    ]
    lanes = []
    for css_class, label, steps in (("before", "Before Inthora", before), ("after", "With Inthora", after)):
        items = []
        for name, title, text in steps:
            items.append(
                f'<li><details><summary>{ui_icon(name)}<span>{title}</span></summary>'
                f'<p>{text}</p></details></li>'
            )
        lanes.append(
            f'<section class="workflow-lane {css_class}"><div class="workflow-title">'
            f'<h3>{label}</h3><span>{len(steps)} steps</span></div><ol>{"".join(items)}</ol></section>'
        )

    controls = [
        ("shield", "Read-only by design"),
        ("fingerprint", "Personal data masked before AI"),
        ("receipt", "Every query audited"),
        ("database", "Queries run at the source"),
    ]
    control_links = "".join(
        f'<a href="{market.path("security")}">{ui_icon(name)}<span>{label}</span></a>'
        for name, label in controls
    )
    trust_band = f'<nav class="control-band" aria-label="Data safeguards"><div class="wrap">{control_links}</div></nav>'

    if market.label == "EU":
        chat_question = "Which EU market led in net sales last quarter?"
        chat_answer = "Germany led at €420,000, followed by France at €320,000."
        follow_up_question = "How far ahead was Germany?"
        follow_up_answer = "Germany was €100,000 ahead of France on the same reporting basis."
        home_file = "home-eu.html"
    else:
        chat_question = "Which UK region led in net sales last quarter?"
        chat_answer = "London led at £420,000, followed by the North West at £320,000."
        follow_up_question = "How far ahead was London?"
        follow_up_answer = "London was £100,000 ahead of the North West on the same reporting basis."
        home_file = "home.html"

    static = ROOT / "static"
    workflow = (static / "home-workflow.html").read_text().format(lanes="".join(lanes))
    chat = (static / "home-chat.html").read_text().format(
        region=market.prefix,
        sparkle=ui_icon("sparkle"),
        chat_question=chat_question,
        chat_answer=chat_answer,
        follow_up_question=follow_up_question,
        follow_up_answer=follow_up_answer,
    )
    return (static / home_file).read_text().format(
        region=market.prefix, currency=market.currency, symbol=market.symbol,
        trust_band=trust_band, workflow=workflow, chat=chat,
    )


def build(preview, eu_origin):
    uk_origin = PREVIEW_ORIGIN if preview else UK_ORIGIN
    uk_pages = {**PAGES, "blog": ["Blog", "Inthora’s AI analytics blog", "Practical guides to evaluating AI analytics, read-only SQL and reporting controls for UK teams.", [], ["resources", "security"]],
                **{slug: variants["uk"] for slug, variants in BLOG.items()}}
    eu_pages = {**EU_PAGES, "blog": ["Blog", "Inthora’s AI analytics blog for EU teams", "Practical guides to testing governed text-to-SQL and sharing metrics across European teams.", [], ["resources", "security"]],
                **{slug: variants["eu"] for slug, variants in BLOG.items()}}
    for pages in (uk_pages, eu_pages):
        resources = pages["resources"]
        pages["resources"] = [*resources[:-1], [*resources[-1], "blog"]]
    markets = (
        Market("UK", "/uk", "en-GB", "GBP", "£", uk_origin,
               "Inthora helps UK teams ask questions in plain English and get answers from their data using read-only SQL, sensitive data masking and an audit trail.", uk_pages),
        Market("EU", "/eu", "en", "EUR", "€", eu_origin,
               "Explore Inthora’s governed AI analytics platform for EU teams, with read-only queries, an audit trail and deployment options for enterprise buyers.", eu_pages),
    )
    if PAGES.keys() != EU_PAGES.keys():
        raise ValueError("The UK and EU page slugs must match for regional navigation")

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    for asset in ("site.css", "site.js", "motion.js", "icon.svg", "brand-icon.png"):
        shutil.copyfile(ROOT / "static" / asset, DIST / "assets" / asset)
    shutil.copytree(ROOT / "static" / "fonts", DIST / "assets" / "fonts")
    shutil.copytree(ROOT / "static" / "images", DIST / "assets" / "images")
    for market in markets:
        is_eu = market.label == "EU"
        home_title = "Governed AI Analytics for EU Teams" if is_eu else HOME_TITLE
        home = homepage(market)
        folder = DIST / market.prefix.lstrip("/")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "index.html").write_text(layout("", home_title, market.home_description, home, market, markets, preview))
        for slug, data in market.pages.items():
            page = folder / slug
            page.mkdir(parents=True, exist_ok=True)
            body = pricing_page(market, data[1]) if slug == "pricing" else render_page(slug, data, market)
            (page / "index.html").write_text(layout(slug, data[1], data[2], body, market, markets, preview))

    (DIST / "index.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex, follow"><title>Inthora</title></head><body><main><h1>Inthora</h1><a href="/uk/">United Kingdom</a> · <a href="/eu/">European Union</a></main></body></html>', encoding="utf-8")
    missing = '<section class="wrap section"><h1>Page not found</h1><p class="lede"><a href="/uk/">Return to Inthora UK</a> or <a href="/eu/">visit Inthora EU</a>.</p></section>'
    (DIST / "404.html").write_text(layout("404", "Page not found", "Choose the Inthora UK or EU site.", missing, markets[0], markets, preview))

    sitemaps = {}
    for market in markets:
        sitemaps.setdefault(market.origin, []).extend(market.canonical(slug) for slug in ("", *market.pages))
    for origin, urls in sitemaps.items():
        folder = DIST if origin == uk_origin else DIST / "eu"
        entries = "\n".join(f"  <url><loc>{escape(url)}</loc></url>" for url in urls)
        (folder / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n')
    sitemap_refs = "\n".join(
        f"Sitemap: {origin}{'' if origin == uk_origin else '/eu'}/sitemap.xml"
        for origin in sitemaps
    )
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n{sitemap_refs}\n")
    redirects = [f"/{slug}.html /uk/{slug}/ 301" for slug in PAGES]
    redirects += [f"/in/pricing{suffix} /uk/pricing/ 301" for suffix in ('.html', '', '/')]
    (DIST / "_redirects").write_text("\n".join(redirects) + "\n")
    (DIST / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    prepare(DIST, "Inthora", "blog", "export default {fetch(request, env) {return editorialFetch(request, env, () => env.ASSETS.fetch(request), true);}};")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", action="store_true", help="Enable indexing for a coordinated UK domain launch")
    parser.add_argument("--eu-origin", help="Final HTTPS origin for the EU routes")
    parser.add_argument("--zip", type=Path, help="Bundle the built files for direct upload")
    args = parser.parse_args()
    if args.production and not args.eu_origin:
        parser.error("--production requires the final --eu-origin")
    origin = args.eu_origin or PREVIEW_ORIGIN
    parsed = urlsplit(origin)
    if parsed.scheme != "https" or not parsed.hostname or parsed.netloc != parsed.hostname or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        parser.error("--eu-origin must be an HTTPS origin without a path, port, query or fragment")
    build(preview=not args.production, eu_origin=origin.rstrip("/"))
    if args.zip:
        with ZipFile(args.zip, mode="w", compression=ZIP_DEFLATED) as bundle:
            for file in sorted(DIST.rglob("*")):
                if file.is_file():
                    bundle.write(file, file.relative_to(DIST))
