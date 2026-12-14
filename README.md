# Inthora Gateway Hub

[Abdullah IyandaOlohun Musa](https://github.com/AiM-analyst) contributed to the UK and EU website frontend, localisation and SEO. Inthora’s brand and original materials belong to their respective owners.

Static marketing site with UK pages at the root and EU pages under `/eu/`. Python 3 builds the site from `pages.json`, `pages-eu.json`, `build.py` and `static/` with no third-party dependencies.

```sh
python3 build.py --zip inthora-pages.zip
python3 -m http.server 8204 --directory dist
```

Upload the ZIP to the existing `inthora-gateway-hub` Cloudflare Pages project. The review build uses `noindex, follow` while the final domains are pending.

For a coordinated domain launch, run `python3 build.py --production --eu-origin https://YOUR-EU-HOST --zip inthora-pages.zip`, using the origin that will serve `/eu/`. Use `https://www.inthora.co.uk` for the EU origin if both editions will use that domain. The production build enables indexing and adds reciprocal `en-GB` and `en` links. Google supports English as a language code and ignores the reserved EU regional code. If the .com edition also participates in this group, coordinate the alternate annotations across all participating URLs.

Legacy UK redirects are generated in `dist/_redirects`. Contact links prepare email to help@inthora.com with a region-specific subject. The GBP and EUR calculators run in the browser.

## Regional routing and editor

The homepage uses Cloudflare's country lookup, with a UK fallback. Direct `/uk/` and `/eu/` links keep their region. The footer links can save a preferred region for future homepage visits.

Editors use `/admin/` to edit existing page copy and search metadata, create both regional versions of a blog post, and save drafts or publish. Published content is rendered on the site without a Git push. New articles appear in the regional blog indexes and XML sitemap. The database retains edits when a new frontend build is deployed.

1. Create a dedicated D1 database, apply `cms/schema.sql`, and bind it to the Pages project as `CMS_DB`.
2. In Cloudflare Zero Trust, create a path-scoped Access application that protects `/admin`, `/admin/` and its subpaths. Use the email one-time PIN provider and an Allow policy for the named editors. Keep site content outside the editor path publicly accessible.
3. Set the Pages production variables `CMS_ACCESS_ISSUER` to the Access team URL, `CMS_ACCESS_AUD` to the application audience, and `CMS_EDITORS` to the comma-separated editor email list. Apply the Access application to the final hostname as well during a domain migration. Keep the editor list and deployment credentials in Cloudflare settings.
4. Redeploy the Pages build. Verify an allowed editor can sign in and save a draft, and that visitors without an approved identity cannot use the editor or API.

The frontend still serves its built-in content when the editorial database is unavailable.
