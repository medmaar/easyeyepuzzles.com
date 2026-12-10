# easyeyepuzzles.com

Website for **EasyEye Puzzles**: large print puzzle and activity books for seniors and readers with low vision (Italian, French, and more languages coming).

It's a static site hosted on **Cloudflare Pages** and deployed automatically on every push to `main`.

## Structure

```
data/products.json     # the catalog: 9 books + 11 bundles (titles, English titles, descriptions, prices, Hotmart offer codes)
tools/build_catalog.py # generates public/books/<id>.html, books.html, bundles.html and sitemap.xml
public/                # the website (Cloudflare Pages output directory)
  assets/products/     # covers (<id>.jpg, 800 x 1044)
  _redirects           # old product URLs -> /books
  paypal.html          # /paypal: same catalog; each product has its own PayPal checkout page at /p/<id> (generated)
```

The home, about, contact and legal pages are plain static HTML; edit them directly.
The generated pages copy their header and footer from `public/about.html`.

## Add or edit a product

1. Edit `data/products.json` (each product has its own Hotmart `offer` code).
2. Add the cover as `public/assets/products/<id>.jpg`.
3. Run `python3 tools/build_catalog.py`, then commit and push to `main`.

## Cloudflare Pages settings

- Framework preset: None
- Build command: *(empty)*
- Build output directory: `public`

## PayPal shop (/paypal)

`/paypal` lists the same products; each one has its own checkout page at `/p/<id>` that pays through PayPal (PayPal account or debit/credit card as a guest). It uses PayPal Payments Standard, so only the receiving email is needed (`PAYPAL_EMAIL` in `tools/build_catalog.py`). PayPal does not deliver the PDFs: send them by email after each payment notification. The page is noindex and not in the nav.
