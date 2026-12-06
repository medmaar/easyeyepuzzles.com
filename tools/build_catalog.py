#!/usr/bin/env python3
"""Builds the product catalog from data/products.json.

Generates:
  public/books/<id>.html   one page per product (books and bundles), each with
                           its own Hotmart overlay checkout ("offer" code)
  public/books.html        the single books listing
  public/bundles.html      the bundles listing

The site header and footer are copied from public/about.html, so edit them there
(and in the other static pages) and re-run this script.

Covers: public/assets/products/<id>.jpg (800 x 1044). Pass the source folder
(one sub-folder per product, named like "folder" in the JSON) to re-convert them:

    python3 tools/build_catalog.py ["/path/to/all books and prices filtered"]
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
SITE = 'https://easyeyepuzzles.com'
IMG_W, IMG_H = 800, 1044

products = json.load(open(os.path.join(ROOT, 'data', 'products.json'), encoding='utf-8'))
singles = [p for p in products if p['kind'] == 'single']
bundles = [p for p in products if p['kind'] == 'bundle']
by_pdf = {p['books'][0]['pdf']: p for p in singles}

if len(sys.argv) > 1:
    from PIL import Image
    os.makedirs(os.path.join(PUB, 'assets', 'products'), exist_ok=True)
    for p in products:
        im = Image.open(os.path.join(sys.argv[1], p['folder'], p['srcImage'])).convert('RGB').resize((IMG_W, IMG_H), Image.LANCZOS)
        im.save(os.path.join(PUB, 'assets', 'products', p['id'] + '.jpg'), 'JPEG', quality=85, optimize=True, progressive=True)

layout = open(os.path.join(PUB, 'about.html'), encoding='utf-8').read()
BODY_TOP = layout[layout.index('<body>'):layout.index('<main id="main">')].replace(' aria-current="page"', '')
BODY_END = layout[layout.index('</main>'):]
HEAD_COMMON = layout[layout.index('<meta name="twitter:card"'):layout.index('</head>')]
HEAD_COMMON = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', HEAD_COMMON, flags=re.S)

e = lambda s: html.escape(str(s), quote=True)

def en_title(p):
    """('Easy Crosswords for Seniors', 'Large Print Italian Puzzle Book (PDF)')"""
    a, b = p['english'].rsplit(' – ', 1)
    return a.strip(), b.strip()

def it_short(t):
    return t.split(': ', 1)[0] if ': ' in t else t.rsplit(' – Cofanetto', 1)[0]

def ptype(p):
    t = p['title'].lower()
    if p['kind'] == 'bundle': return 'bundle'
    if 'cruciverba' in t: return 'crossword'
    if 'parole intrecciate' in t: return 'word-search'
    return 'activity-book'

TYPE_LABEL = {'crossword': 'Crossword', 'word-search': 'Word Search', 'activity-book': 'Activity Book'}
def type_label(p):
    return '%d-book bundle' % len(p['books']) if p['kind'] == 'bundle' else TYPE_LABEL[ptype(p)]

def url(p): return '/books/' + p['id']
def img(p): return '/assets/products/%s.jpg' % p['id']

def nav(active):
    return BODY_TOP.replace(f'<li><a href="{active}">', f'<li><a href="{active}" aria-current="page">', 1) if active else BODY_TOP

def page(path, active, title, desc, image, ld, main):
    ldtag = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>\n' if ld else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | EasyEye Puzzles</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="EasyEye Puzzles">
<meta property="og:title" content="{e(title)} | EasyEye Puzzles">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}{image}">
{HEAD_COMMON}{ldtag}</head>
{nav(active)}<main id="main">
{main}
{BODY_END}'''

def card(p):
    short, _ = en_title(p)
    lv = '<span class="tag tag-lv">Extra-large print</span>' if 'ipovedenti' in p['id'] else ''
    save = f'<span class="tag tag-lv">Save ${p["save"]}</span>' if p.get('save') else ''
    was = f' <s class="was" aria-label="Regular price ${p["value"]}">${p["value"]}</s>' if p.get('value') else ''
    return f'''<article class="book-card" data-lang="it" data-type="{ptype(p)}">
  <div class="cover"><img src="{img(p)}" alt="Cover of {e(short)}" width="{IMG_W}" height="{IMG_H}" loading="lazy"></div>
  <div class="body">
    <div class="tags"><span class="tag">{e(type_label(p))}</span>{save}{lv}</div>
    <h3><a href="{url(p)}">{e(short)}</a></h3>
    <p class="sub"><span lang="it">{e(it_short(p['title']))}</span> &middot; puzzles in Italian</p>
    <div class="card-foot"><span><span class="price">${p['price']}</span>{was}</span><span class="more" aria-hidden="true">Buy now &rarr;</span></div>
  </div>
</article>'''

STYLE = '''<style>
  .buy-big { display:block; width:100%; font-size:1.6rem; padding:22px 28px; border-radius:14px; text-align:center; }
  .price-xl { font-size:3.4rem; line-height:1; font-weight:800; }
  .lang-note { display:flex; gap:12px; align-items:flex-start; background:#fff7dc; border:2px solid #ffc83d; border-radius:12px; padding:14px 16px; font-size:1.1rem; margin:18px 0; color:#14213d; }
  .lang-note svg { flex:0 0 36px; width:36px; height:24px; margin-top:3px; border-radius:3px; }
  .save-line { font-size:1.25rem; font-weight:700; margin:10px 0 16px; }
  .en-summary { font-size:1.25rem; }
  @media (max-width: 760px) { .book-detail .cover-lg { max-width: 230px; margin: 0 auto; } }
  .it-desc { border-left:4px solid #ffc83d; padding-left:16px; }
  #custom-element-lightbox-overlay { background: #0b1326 !important; opacity: .75 !important; z-index: 9998; }
  #custom-element-lightbox-modal {
    z-index: 9999; top: 4vh !important; width: 94vw !important; max-width: 560px !important;
    height: 92vh; min-height: 0 !important; max-height: 92vh !important;
    overflow: hidden !important; background: #fff; border-radius: 18px; box-shadow: 0 24px 60px rgba(0,0,0,.45);
  }
  #custom-element-lightbox-modal iframe { width: 100% !important; min-width: 0 !important; height: 100% !important; min-height: 0 !important; }
  .hm-close { position: absolute; top: 10px; right: 10px; z-index: 2; width: 44px; height: 44px; border-radius: 50%;
    border: 0; background: #14213d; color: #fff; font-size: 26px; line-height: 44px; cursor: pointer; }
  .hm-close:focus-visible { outline: 3px solid #ffc83d; outline-offset: 2px; }
</style>'''

CHECKOUT_JS = '''<script>
  (function () {
    // Hotmart picks the checkout language from the visitor's country.
    // English-speaking browsers get an English checkout for their own country.
    var lang = (navigator.language || 'en-US').split('-');
    var opts = { off: '__OFFER__' };
    if (lang[0].toLowerCase() === 'en') opts.countryIsoCode = (lang[1] || 'US').toUpperCase();
    var s = document.createElement('script');
    s.src = 'https://checkout.hotmart.com/lib/hotmart-checkout-elements.js';
    s.onload = function () {
      var checkout = checkoutElements.init('overlayCheckout', opts);
      checkout.attach('#payment_button');
      document.getElementById('payment_button').addEventListener('click', function () {
        setTimeout(function () {
          var modal = document.getElementById('custom-element-lightbox-modal');
          if (!modal || modal.querySelector('.hm-close')) return;
          var x = document.createElement('button');
          x.type = 'button'; x.className = 'hm-close'; x.setAttribute('aria-label', 'Close checkout'); x.innerHTML = '&times;';
          x.onclick = function () { checkout.destroy(); document.body.style.overflow = ''; };
          modal.appendChild(x);
          document.body.style.overflow = 'hidden';
          document.getElementById('custom-element-lightbox-overlay').addEventListener('click', function () { document.body.style.overflow = ''; });
        }, 0);
      });
      document.addEventListener('keyup', function (e) { if (e.key === 'Escape') document.body.style.overflow = ''; });
    };
    document.head.appendChild(s);
  })();
  document.querySelectorAll('[data-buy]').forEach(function (b) {
    b.addEventListener('click', function () { document.getElementById('payment_button').click(); });
  });
</script>'''

IT_FLAG = '<svg viewBox="0 0 3 2" preserveAspectRatio="none" aria-hidden="true"><rect width="1" height="2" fill="#009246"/><rect x="1" width="1" height="2" fill="#fff"/><rect x="2" width="1" height="2" fill="#ce2b37"/></svg>'

def product_page(p):
    short, sub = en_title(p)
    bundle = p['kind'] == 'bundle'
    noun = 'bundle' if bundle else 'book'
    was = f'<s class="was" style="font-size:1.5rem;margin-left:12px" aria-label="Regular price ${p["value"]}">${p["value"]}</s>' if bundle else ''
    save = f'<p class="save-line">You save ${p["save"]} compared with buying the {len(p["books"])} books separately.</p>' if bundle else ''
    facts = [('Puzzle language', 'Italian'), ('Format', 'Printable PDF, 8.5 &times; 11 in')]
    if bundle: facts.append(('Books', str(len(p['books']))))
    facts += [('Pages', str(p['pages'])), ('Solutions', 'Included')]
    facts_html = ''.join(f'<li><b>{k}</b>{v}</li>' for k, v in facts)
    incl = ''
    if bundle:
        items = []
        for b in p['books']:
            q = by_pdf.get(b['pdf'])
            name = f'<a href="{url(q)}">{e(b["english"])}</a>' if q else f'<strong>{e(b["english"])}</strong>'
            extra = f', ${q["price"]} on its own' if q else ''
            items.append(f'<li>{name} <span class="muted">(<span lang="it">{e(b["title"])}</span>, {b["pages"]} pages{extra})</span></li>')
        incl = '<h2>What\'s included</h2>\n        <ul class="check-list" style="font-size:1.1rem">' + ''.join(items) + '</ul>'
    related = [q for q in bundles if any(b['pdf'] == p['books'][0]['pdf'] for b in q['books'])] if not bundle else []
    rel_html = ''
    if related:
        rel_html = f'''<section class="section-alt" aria-labelledby="save">
  <div class="container">
    <div class="section-head"><div><h2 id="save">Save with a bundle</h2><p>This book is also part of these bundles.</p></div><a class="btn btn-ghost" href="/bundles">All bundles</a></div>
    <div class="book-grid">
{chr(10).join(card(q) for q in related)}
    </div>
  </div>
</section>'''
    ld = {'@context': 'https://schema.org', '@type': 'Product' if bundle else 'Book', 'name': short,
          'alternateName': p['title'], 'description': p['summary'], 'image': SITE + img(p), 'url': SITE + url(p),
          'inLanguage': 'it', ('brand' if bundle else 'publisher'): {'@type': 'Organization', 'name': 'EasyEye Puzzles'},
          'offers': {'@type': 'Offer', 'price': '%d.00' % p['price'], 'priceCurrency': 'USD', 'url': SITE + url(p),
                     'availability': 'https://schema.org/InStock'}}
    if not bundle: ld.update({'numberOfPages': p['pages'], 'bookFormat': 'https://schema.org/EBook'})
    crumb = '<a href="/bundles">Bundles</a>' if bundle else '<a href="/books">Books</a>'
    main = f'''{STYLE}
<section>
  <div class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a> &rsaquo; {crumb} &rsaquo; {e(short)}</nav>
    <div class="book-detail">
      <div class="cover-lg"><img src="{img(p)}" alt="Cover of {e(short)}" width="{IMG_W}" height="{IMG_H}"></div>
      <div>
        <div class="tags"><span class="tag tag-it">Puzzles in Italian</span><span class="tag">{e(type_label(p))}</span><span class="tag tag-lv">Large print</span></div>
        <h1 style="margin-top:14px">{e(short)}</h1>
        <p style="font-size:1.2rem;margin-top:-4px">{e(sub)}</p>
        <p class="original" lang="it">Italian title: {e(p['title'])}</p>
        <div class="buy-box">
          <div class="price-block" style="align-items:baseline"><span class="price price-xl">${p['price']}</span>{was}<span class="muted" style="margin-left:10px">USD</span></div>
          {save}<!-- Hotmart overlay checkout (offer {p['offer']}) -->
          <button class="btn btn-accent buy-big" type="button" id="payment_button">Buy now &middot; ${p['price']}</button>
          <p class="muted" style="margin:12px 0 0;font-size:1.05rem;text-align:center">&#128274; Secure checkout by Hotmart &middot; card or PayPal &middot; <a href="/refund-policy">30-day money-back guarantee</a></p>
        </div>
        <div class="lang-note">{IT_FLAG}<span><strong>Please note:</strong> the puzzles in this {noun} are written in <strong>Italian</strong>. You receive {'the printable PDFs' if bundle else 'a printable PDF'} by email after purchase.</span></div>
        <ul class="facts">{facts_html}</ul>
        <h2>About this {noun}</h2>
        <p class="en-summary">{e(p['summary'])}</p>
        {incl}
        <h3 style="margin-top:28px">Original description (Italian)</h3>
        <p class="it-desc" lang="it">{e(p['description'])}</p>
        <p style="margin-top:28px"><button class="btn btn-accent buy-big" type="button" data-buy>Buy now &middot; ${p['price']}</button></p>
      </div>
    </div>
  </div>
</section>
{rel_html}
{CHECKOUT_JS.replace('__OFFER__', p['offer'])}'''
    return page(url(p), '/bundles' if bundle else '/books', f'{short} ({sub})', p['summary'][:157].rsplit(' ', 1)[0] + '…' if len(p['summary']) > 160 else p['summary'], img(p), ld, main)

os.makedirs(os.path.join(PUB, 'books'), exist_ok=True)
for p in products:
    open(os.path.join(PUB, 'books', p['id'] + '.html'), 'w', encoding='utf-8').write(product_page(p))

types = [('crossword', 'Crosswords'), ('word-search', 'Word Search'), ('activity-book', 'Activity Books')]
chips = '<button class="chip" type="button" data-filter="type" data-value="all">All books</button>' + ''.join(
    f'<button class="chip" type="button" data-filter="type" data-value="{k}">{v} ({sum(1 for p in singles if ptype(p) == k)})</button>' for k, v in types)
books_main = f'''<section>
  <div class="container">
    <h1>Large print Italian puzzle books</h1>
    <p class="lead" style="max-width:62ch;color:var(--ink-soft)">Crosswords, word searches and activity books in big, clear print for seniors and readers with low vision. The puzzles are in <strong>Italian</strong>; each book is a printable PDF with full solutions. Want more than one? <a href="/bundles">Save with a bundle</a>.</p>
    <div class="filter-group" role="group" aria-label="Filter by puzzle type"><span class="label">Puzzle type:</span>{chips}</div>
    <p class="result-count" data-result-count aria-live="polite"></p>
    <div class="book-grid" data-catalog>
{chr(10).join(card(p) for p in singles)}
    </div>
  </div>
</section>'''
open(os.path.join(PUB, 'books.html'), 'w', encoding='utf-8').write(page('/books', '/books', 'Large Print Italian Puzzle Books',
    'Large print Italian crosswords, word searches and activity books for seniors and low vision. Printable PDFs with solutions, from $9.',
    img(singles[0]), None, books_main))

bundles_main = f'''<section>
  <div class="container">
    <h1>Bundles &amp; savings</h1>
    <p class="lead" style="max-width:62ch;color:var(--ink-soft)">Get several of our large print Italian puzzle books together and pay less than buying them one by one. Every bundle is delivered as printable PDFs with full solutions.</p>
    <div class="book-grid">
{chr(10).join(card(p) for p in bundles)}
    </div>
  </div>
</section>'''
open(os.path.join(PUB, 'bundles.html'), 'w', encoding='utf-8').write(page('/bundles', '/bundles', 'Bundles & Savings',
    'Save on large print Italian puzzle books with EasyEye Puzzles bundles: from 3-book sets to the complete 10-book collection.',
    img(bundles[-1]), None, bundles_main))

# sitemap
static = ['/', '/books', '/bundles', '/about', '/contact', '/terms', '/privacy', '/refund-policy', '/shipping-policy', '/cookie-policy', '/accessibility']
urls = static + [url(p) for p in products]
open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{SITE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
print('built', len(products), 'product pages, books.html, bundles.html, sitemap.xml')
