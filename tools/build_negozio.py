#!/usr/bin/env python3
"""Builds the Italian shop (/negozio) from data/negozio.json.

Each product gets public/negozio/<id>.html with its own Hotmart overlay checkout
(offer code in "offer"), plus a listing page public/negozio.html.
The site header and footer are copied from public/books.html, so run this after
tools/build.ps1 whenever the shared layout changes.

Images: optional source PNG/JPG folder as first argument; each product's
"folder/srcImage" is converted to public/assets/negozio/<id>.jpg.

    python3 tools/build_negozio.py ["/path/to/all books and prices filtered"]
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
SITE = 'https://easyeyepuzzles.com'
IMG_W, IMG_H = 800, 1044

products = json.load(open(os.path.join(ROOT, 'data', 'negozio.json'), encoding='utf-8'))
by_pdf = {p['books'][0]['pdf']: p for p in products if p['kind'] == 'single'}
# Books sold in bundles that have no single product in this shop: link the existing book page.
EXTERNAL = {'Parole Intrecciate per Anziani e Ipovedenti.pdf': '/books/parole-intrecciate-anziani-ipovedenti'}

if len(sys.argv) > 1:
    from PIL import Image
    os.makedirs(os.path.join(PUB, 'assets', 'negozio'), exist_ok=True)
    for p in products:
        im = Image.open(os.path.join(sys.argv[1], p['folder'], p['srcImage'])).convert('RGB')
        im = im.resize((IMG_W, IMG_H), Image.LANCZOS)
        im.save(os.path.join(PUB, 'assets', 'negozio', p['id'] + '.jpg'), 'JPEG', quality=85, optimize=True, progressive=True)

layout = open(os.path.join(PUB, 'books.html'), encoding='utf-8').read()
body_top = layout[layout.index('<body>'):layout.index('<main id="main">')]
body_top = body_top.replace(' aria-current="page"', '')
body_top = body_top.replace('<li><a href="/negozio">', '<li><a href="/negozio" aria-current="page">')
body_end = layout[layout.index('</main>'):]
head_common = layout[layout.index('<meta name="twitter:card"'):layout.index('</head>')]
head_common = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', head_common, flags=re.S)

e = lambda s: html.escape(s, quote=True)

def split_title(t):
    if ': ' in t:
        a, b = t.split(': ', 1)
    elif ' – Cofanetto' in t:
        a, b = t.rsplit(' – Cofanetto', 1); b = 'Cofanetto' + b
    else:
        a, b = t, ''
    return a.strip(), b.strip()

def kind_tag(p):
    t = p['title'].lower()
    if p['kind'] == 'bundle': return 'Cofanetto da %d libri' % len(p['books'])
    if 'cruciverba' in t: return 'Cruciverba'
    if 'parole intrecciate' in t: return 'Parole intrecciate'
    return 'Libro di attività'

def page(path, title, desc, img, ld, main):
    url = SITE + path
    return f'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | EasyEye Puzzles</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="EasyEye Puzzles">
<meta property="og:title" content="{e(title)} | EasyEye Puzzles">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{img}">
<meta property="og:locale" content="it_IT">
{head_common}{'<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>' if ld else ''}
</head>
{body_top}<main id="main">
{main}
{body_end}'''

def card(p):
    short, _ = split_title(p['title'])
    lv = '<span class="tag tag-lv">Caratteri molto grandi</span>' if 'ipovedenti' in p['id'] else ''
    foot = f'<span class="price">${p["price"]}</span>'
    if p.get('value'): foot += f' <s class="was">${p["value"]}</s>'
    return f'''<article class="book-card">
  <div class="cover"><img src="/assets/negozio/{p['id']}.jpg" alt="Copertina di {e(short)}" width="{IMG_W}" height="{IMG_H}" loading="lazy"></div>
  <div class="body">
    <div class="tags"><span class="tag tag-it">Italiano</span><span class="tag">{e(kind_tag(p))}</span>{lv}</div>
    <h3><a href="/negozio/{p['id']}">{e(short)}</a></h3>
    <p class="sub">{e(p['english'])}</p>
    <div class="card-foot"><span>{foot}</span><span class="more" aria-hidden="true">Scopri &rarr;</span></div>
  </div>
</article>'''

CHECKOUT = '''          <button class="btn btn-accent" type="button" id="payment_button">Acquista ora</button>
          <p class="muted" style="margin:10px 0 0;font-size:.95rem">&#128274; Pagamento sicuro con Hotmart &middot; carta o PayPal</p>
          <style>
            #custom-element-lightbox-overlay { background: #0b1326 !important; opacity: .75 !important; z-index: 9998; }
            #custom-element-lightbox-modal {
              z-index: 9999; top: 4vh !important; width: 94vw !important; max-width: 560px !important;
              height: 92vh; min-height: 0 !important; max-height: 92vh !important;
              overflow: hidden !important; background: #fff; border-radius: 18px;
              box-shadow: 0 24px 60px rgba(0,0,0,.45);
            }
            #custom-element-lightbox-modal iframe { width: 100% !important; min-width: 0 !important; height: 100% !important; min-height: 0 !important; }
            .hm-close {
              position: absolute; top: 10px; right: 10px; z-index: 2; width: 44px; height: 44px; border-radius: 50%;
              border: 0; background: #14213d; color: #fff; font-size: 26px; line-height: 44px; cursor: pointer;
            }
            .hm-close:focus-visible { outline: 3px solid #ffc83d; outline-offset: 2px; }
          </style>
          <script>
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
                    x.type = 'button'; x.className = 'hm-close'; x.setAttribute('aria-label', 'Chiudi'); x.innerHTML = '&times;';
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
          </script>'''

def product_page(p):
    short, sub = split_title(p['title'])
    path = '/negozio/' + p['id']; img = '/assets/negozio/%s.jpg' % p['id']
    bundle = p['kind'] == 'bundle'
    was = f'<s class="was" aria-label="Valore dei singoli libri ${p["value"]}">${p["value"]}</s>' if bundle else ''
    save = f'<p style="margin:6px 0 12px;font-weight:700;color:var(--accent-ink, inherit)">Risparmi ${p["save"]} rispetto ai singoli volumi</p>' if bundle else ''
    facts = [('Lingua', 'Italiano'), ('Formato', 'PDF stampabile, 8,5 &times; 11 pollici')]
    if bundle: facts.append(('Libri', str(len(p['books']))))
    facts += [('Pagine', str(p['pages'])), ('Soluzioni', 'Incluse')]
    facts_html = ''.join(f'<li><b>{k}</b>{v}</li>' for k, v in facts)
    incl = ''
    if bundle:
        items = []
        for b in p['books']:
            href = ('/negozio/' + by_pdf[b['pdf']]['id']) if b['pdf'] in by_pdf else EXTERNAL.get(b['pdf'])
            name = f'<a href="{href}">{e(b["title"])}</a>' if href else e(b['title'])
            price = f', ${by_pdf[b["pdf"]]["price"]}' if b['pdf'] in by_pdf else ''
            items.append(f'<li>{name} <span class="muted">({b["pages"]} pagine{price})</span></li>')
        incl = '<h2>Cosa è incluso</h2>\n        <ul class="check-list">' + ''.join(items) + '</ul>'
    related = [q for q in products if q['kind'] == 'bundle' and any(b['pdf'] == p['books'][0]['pdf'] for b in q['books'])] if not bundle else []
    rel_html = ''
    if related:
        rel_html = f'''<section class="section-alt" aria-labelledby="save">
  <div class="container">
    <div class="section-head"><div><h2 id="save">Risparmia con un cofanetto</h2><p>Questo libro è incluso anche in questi cofanetti.</p></div><a class="btn btn-ghost" href="/negozio#cofanetti">Tutti i cofanetti</a></div>
    <div class="book-grid">
{chr(10).join(card(q) for q in related)}
    </div>
  </div>
</section>'''
    ld = {'@context': 'https://schema.org', '@type': 'Product' if bundle else 'Book', 'name': p['title'],
          'alternateName': p['english'], 'description': p['description'], 'image': SITE + img, 'url': SITE + path,
          'inLanguage': 'it', 'brand' if bundle else 'publisher': {'@type': 'Organization', 'name': 'EasyEye Puzzles'},
          'offers': {'@type': 'Offer', 'price': '%d.00' % p['price'], 'priceCurrency': 'USD', 'url': SITE + path,
                     'availability': 'https://schema.org/InStock'}}
    if not bundle: ld.update({'numberOfPages': p['pages'], 'bookFormat': 'https://schema.org/EBook'})
    main = f'''<section>
  <div class="container">
    <nav class="breadcrumb" aria-label="Breadcrumb"><a href="/">Home</a> &rsaquo; <a href="/negozio">Negozio</a> &rsaquo; {'<a href="/negozio#cofanetti">Cofanetti</a> &rsaquo; ' if bundle else ''}{e(short)}</nav>
    <div class="book-detail">
      <div class="cover-lg"><img src="{img}" alt="Copertina di {e(short)}" width="{IMG_W}" height="{IMG_H}"></div>
      <div>
        <div class="tags"><span class="tag tag-it">Italiano</span><span class="tag">{e(kind_tag(p))}</span><span class="tag tag-lv">Caratteri grandi</span></div>
        <h1 style="margin-top:14px">{e(short)}</h1>
        {f'<p style="font-size:1.15rem">{e(sub)}</p>' if sub else ''}
        <p class="original" lang="en">{e(p['english'])}</p>
        <div class="buy-box">
          <div class="price-block"><span class="price price-lg">${p['price']}</span>{was}<span class="muted">USD &middot; PDF stampabile inviato via email</span></div>
          {save}<!-- Hotmart overlay checkout (offer {p['offer']}) -->
{CHECKOUT.replace('__OFFER__', p['offer'])}
        </div>
        <ul class="facts">{facts_html}</ul>
        <h2>Descrizione</h2>
        <p>{e(p['description'])}</p>
        {incl}
      </div>
    </div>
  </div>
</section>
{rel_html}'''
    desc = p['description'] if len(p['description']) <= 160 else p['description'][:157].rsplit(' ', 1)[0] + '…'
    return page(path, short + (' – ' + sub if sub else ''), desc, img, ld, main)

os.makedirs(os.path.join(PUB, 'negozio'), exist_ok=True)
for p in products:
    open(os.path.join(PUB, 'negozio', p['id'] + '.html'), 'w', encoding='utf-8').write(product_page(p))

singles = [p for p in products if p['kind'] == 'single']
bundles = [p for p in products if p['kind'] == 'bundle']
listing = f'''<section>
  <div class="container">
    <h1>Negozio: libri di giochi a caratteri grandi</h1>
    <p class="lead" style="max-width:60ch;color:var(--ink-soft)">Cruciverba, parole intrecciate e libri di attività in italiano, a caratteri grandi per anziani e ipovedenti. Ogni libro è un PDF stampabile con soluzioni complete. Vuoi più libri? <a href="#cofanetti">Risparmia con un cofanetto</a>.</p>
    <h2 id="libri">Libri singoli</h2>
    <div class="book-grid">
{chr(10).join(card(p) for p in singles)}
    </div>
  </div>
</section>
<section class="section-alt" aria-labelledby="cofanetti">
  <div class="container">
    <h2 id="cofanetti">Cofanetti</h2>
    <p class="lead" style="max-width:60ch;color:var(--ink-soft)">Più libri insieme, a un prezzo più basso rispetto ai singoli volumi.</p>
    <div class="book-grid">
{chr(10).join(card(p) for p in bundles)}
    </div>
  </div>
</section>'''
open(os.path.join(PUB, 'negozio.html'), 'w', encoding='utf-8').write(
    page('/negozio', 'Negozio – Libri di giochi a caratteri grandi per anziani', 'Cruciverba, parole intrecciate e libri di attività in italiano, a caratteri grandi per anziani e ipovedenti. PDF stampabili con soluzioni.',
         '/assets/negozio/%s.jpg' % bundles[-1]['id'], None, listing))
print('built', len(products), 'product pages + negozio.html')
