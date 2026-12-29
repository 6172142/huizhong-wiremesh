# Huizhong English site — check against the B2B brief

Brief: clean HTML for each product page and the FAQ page; Organization, BreadcrumbList, Product and FAQPage JSON-LD; SEO + GEO friendly; mobile-first; no shopping cart; inquiry form with drawing upload + WhatsApp button.

## Summary

| Item | Result |
|---|---|
| HTML pages scanned | 100 |
| Product pages | 48 |
| FAQ page questions | 27 |
| Pages with inquiry form | 56 |
| Pages with issues | 0 |
| CSS mobile breakpoints | 12 |
| Images in assets/img | 538 |
| Site size | 39.2 MB |

## Issues by page

None — every page passed all checks.

## What each product page contains

- JSON-LD: Organization (+ WebSite on home), BreadcrumbList, Product (brand, manufacturer, material, countryOfOrigin, additionalProperty specs, no offers/price), FAQPage, WebPage
- SEO: unique title + meta description, canonical, hreflang en / zh-CN / x-default, Open Graph + Twitter card, robots index,follow,max-image-preview:large
- GEO: geo.region CN-13, geo.placename, geo.position, ICBM + Organization PostalAddress + GeoCoordinates
- Mobile-first: viewport, responsive grid, sticky WhatsApp button + topbar WhatsApp + product WhatsApp button
- Inquiry: form data-ajax to inquiry.php with name/email/company/country/phone/quantity/product/message, drawing upload (PDF/JPG/PNG/WEBP/DWG/DXF/ZIP, 8 MB), honeypot, privacy consent, 24h reply note, WhatsApp fallback
- No cart / no fixed price anywhere

