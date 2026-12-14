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
