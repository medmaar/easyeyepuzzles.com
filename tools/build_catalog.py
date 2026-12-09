#!/usr/bin/env python3
"""Builds the product catalog from data/products.json.

Generates:
  public/books/<id>.html   one page per product (books and bundles), each with
                           its own Hotmart overlay checkout ("offer" code)
  public/books.html        the shop: all books and bundles in one listing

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
  .pd { padding-top: 28px; padding-bottom: 120px; }
  .pd .book-detail { align-items: start; }
  .pd h1 { margin: 0 0 6px; }
  .pd .sub { font-size: 1.15rem; color: var(--ink-soft); margin: 0 0 18px; }
  .pd .buy-box { margin: 0 0 18px; }
  .price-row { display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap; margin-bottom: 14px; }
  .price-xl { font-size: 3.2rem; line-height: 1; font-weight: 800; }
  .price-row s { font-size: 1.4rem; color: var(--ink-soft); }
  .price-row .save { font-weight: 700; font-size: 1.1rem; }
  .buy-big { display: block; width: 100%; font-size: 1.6rem; padding: 22px 28px; border-radius: 14px; text-align: center; }
  .trust { margin: 12px 0 0; text-align: center; font-size: 1.05rem; color: var(--ink-soft); }
  .pd .meta { font-size: 1.05rem; color: var(--ink-soft); margin: 0 0 22px; }
  .pd .en-summary { font-size: 1.2rem; }
  .pd .it-desc { border-left: 4px solid #ffc83d; padding-left: 16px; color: var(--ink-soft); }
  .pd .incl { list-style: none; padding: 0; margin: 0 0 8px; font-size: 1.1rem; }
  .pd .incl li { padding: 6px 0; border-bottom: 1px solid rgba(0,0,0,.08); }
  .sticky-buy { position: fixed; left: 0; right: 0; bottom: 0; z-index: 900; background: #14213d; color: #fff;
    box-shadow: 0 -8px 24px rgba(0,0,0,.25); transform: translateY(110%); transition: transform .25s ease; }
  .sticky-buy.show { transform: none; }
  .sticky-buy .container { display: flex; align-items: center; gap: 16px; padding-top: 12px; padding-bottom: 12px; }
  .sticky-buy .t { flex: 1; min-width: 0; font-weight: 700; font-size: 1.1rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sticky-buy .pr { font-size: 1.6rem; font-weight: 800; }
  .sticky-buy .btn { font-size: 1.3rem; padding: 14px 26px; border-radius: 12px; }
  @media (max-width: 760px) {
    .pd { padding-top: 16px; }
    .pd .book-detail { display: block; }
    .pd .cover-lg { float: left; width: 104px; margin: 4px 16px 10px 0; }
    .pd h1 { font-size: 1.7rem; }
    .pd .sub { font-size: 1rem; }
    .pd .buy-box { clear: both; }
    .price-xl { font-size: 2.6rem; }
    .sticky-buy .t { display: none; }
    .sticky-buy .btn { flex: 1; }
  }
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
  var bar = document.querySelector('[data-sticky]'), main = document.getElementById('payment_button');
  if (bar && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (en) {
      var show = !en[0].isIntersecting && en[0].boundingClientRect.top < 0;
      bar.classList.toggle('show', show); bar.setAttribute('aria-hidden', String(!show));
      bar.querySelector('button').tabIndex = show ? 0 : -1;
    }).observe(main);
  }
  document.querySelectorAll('[data-buy]').forEach(function (b) {
    b.addEventListener('click', function () { document.getElementById('payment_button').click(); });
  });
</script>'''

IT_FLAG = '<svg viewBox="0 0 3 2" preserveAspectRatio="none" aria-hidden="true"><rect width="1" height="2" fill="#009246"/><rect x="1" width="1" height="2" fill="#fff"/><rect x="2" width="1" height="2" fill="#ce2b37"/></svg>'

def product_page(p):
    short, sub = en_title(p)
    bundle = p['kind'] == 'bundle'
    was = f'<s aria-label="Regular price ${p["value"]}">${p["value"]}</s><span class="save">You save ${p["save"]}</span>' if bundle else ''
    meta = (f'{len(p["books"])} books &middot; ' if bundle else '') + f'{p["pages"]} pages &middot; printable PDF &middot; solutions included &middot; puzzles in Italian'
    incl = ''
    if bundle:
        incl = '<h2>Included</h2>\n        <ul class="incl">' + ''.join(
            f'<li>{e(b["english"])} <span class="muted">({b["pages"]} pages)</span></li>' for b in p['books']) + '</ul>'
    ld = {'@context': 'https://schema.org', '@type': 'Product' if bundle else 'Book', 'name': short,
          'alternateName': p['title'], 'description': p['summary'], 'image': SITE + img(p), 'url': SITE + url(p),
          'inLanguage': 'it', ('brand' if bundle else 'publisher'): {'@type': 'Organization', 'name': 'EasyEye Puzzles'},
          'offers': {'@type': 'Offer', 'price': '%d.00' % p['price'], 'priceCurrency': 'USD', 'url': SITE + url(p),
                     'availability': 'https://schema.org/InStock'}}
    if not bundle: ld.update({'numberOfPages': p['pages'], 'bookFormat': 'https://schema.org/EBook'})
    main = f"""{STYLE}
<section class="pd">
  <div class="container">
    <div class="book-detail">
      <div class="cover-lg"><img src="{img(p)}" alt="Cover of {e(short)}" width="{IMG_W}" height="{IMG_H}"></div>
      <div>
        <h1>{e(short)}</h1>
        <p class="sub">{e(sub)}</p>
        <div class="buy-box">
          <div class="price-row"><span class="price price-xl">${p['price']}</span>{was}</div>
          <!-- Hotmart overlay checkout (offer {p['offer']}) -->
          <button class="btn btn-accent buy-big" type="button" id="payment_button">Buy now</button>
          <p class="trust">&#128274; Secure payment through Hotmart</p>
        </div>
        <p class="meta">{meta}</p>
        <p class="en-summary">{e(p['summary'])}</p>
        {incl}
        <p class="it-desc" lang="it">{e(p['description'])}</p>
        <p style="margin-top:28px"><button class="btn btn-accent buy-big" type="button" data-buy>Buy now &middot; ${p['price']}</button></p>
      </div>
    </div>
  </div>
</section>
<div class="sticky-buy" data-sticky aria-hidden="true">
  <div class="container"><span class="t">{e(short)}</span><span class="pr">${p['price']}</span><button class="btn btn-accent" type="button" data-buy tabindex="-1">Buy now</button></div>
</div>
{CHECKOUT_JS.replace('__OFFER__', p['offer'])}"""
    return page(url(p), '/books', f'{short} ({sub})', p['summary'][:157].rsplit(' ', 1)[0] + '…' if len(p['summary']) > 160 else p['summary'], img(p), ld, main)

os.makedirs(os.path.join(PUB, 'books'), exist_ok=True)
for p in products:
    open(os.path.join(PUB, 'books', p['id'] + '.html'), 'w', encoding='utf-8').write(product_page(p))

types = [('crossword', 'Crosswords'), ('word-search', 'Word Search'), ('activity-book', 'Activity Books')]
chips = f'<button class="chip" type="button" data-filter="type" data-value="all">Everything ({len(products)})</button>' + ''.join(
    f'<button class="chip" type="button" data-filter="type" data-value="{k}">{v} ({sum(1 for p in products if ptype(p) == k)})</button>' for k, v in types)
books_main = f'''<section>
  <div class="container">
    <h1>Shop large print Italian puzzle books</h1>
    <p class="lead" style="max-width:62ch;color:var(--ink-soft)">Crosswords, word searches and activity books in big, clear print for seniors and readers with low vision, plus money-saving bundles. The puzzles are in <strong>Italian</strong>; everything is a printable PDF with full solutions.</p>
    <div class="filter-group" role="group" aria-label="Filter by puzzle type"><span class="label">Puzzle type:</span>{chips}</div>
    <p class="result-count" data-result-count aria-live="polite"></p>
    <div class="book-grid" data-catalog>
{chr(10).join(card(p) for p in sorted(products, key=lambda p: p['price']))}
    </div>
  </div>
</section>'''
open(os.path.join(PUB, 'books.html'), 'w', encoding='utf-8').write(page('/books', '/books', 'Shop Large Print Italian Puzzle Books',
    'Large print Italian crosswords, word searches, activity books and bundles for seniors and low vision. Printable PDFs with solutions, from $9.',
    img(singles[0]), None, books_main))

# sitemap
static = ['/', '/books', '/about', '/contact', '/terms', '/privacy', '/refund-policy', '/shipping-policy', '/cookie-policy', '/accessibility']
urls = static + [url(p) for p in products]
open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{SITE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
print('built', len(products), 'product pages, books.html, sitemap.xml')

# ---------------------------------------------------------------------------
# /paypal: the same catalog, paid through PayPal (PayPal account or debit/credit
# card as a guest). Uses PayPal Payments Standard, so it needs only the
# receiving account's email: no API keys. Not linked from the nav and kept out
# of search engines (noindex) so it doesn't compete with /books.
PAYPAL_EMAIL = 'jerrd.politch@outlook.com'
PAYPAL_URL = 'https://www.paypal.com/cgi-bin/webscr'
NOINDEX = '<meta name="robots" content="noindex">\n'

def pp_card(p):
    short, _ = en_title(p)
    lv = '<span class="tag tag-lv">Extra-large print</span>' if 'ipovedenti' in p['id'] else ''
    save = f'<span class="tag tag-lv">Save ${p["save"]}</span>' if p.get('save') else ''
    was = f' <s class="was" aria-label="Regular price ${p["value"]}">${p["value"]}</s>' if p.get('value') else ''
    return f'''<article class="book-card" data-lang="it" data-type="{ptype(p)}">
  <div class="cover"><img src="{img(p)}" alt="Cover of {e(short)}" width="{IMG_W}" height="{IMG_H}" loading="lazy"></div>
  <div class="body">
    <div class="tags"><span class="tag">{e(type_label(p))}</span>{save}{lv}</div>
    <h3><a href="#{p['id']}" data-pp="{p['id']}">{e(short)}</a></h3>
    <p class="sub"><span lang="it">{e(it_short(p['title']))}</span> &middot; puzzles in Italian</p>
    <div class="card-foot"><span><span class="price">${p['price']}</span>{was}</span><span class="more" aria-hidden="true">Buy now &rarr;</span></div>
  </div>
</article>'''

pp_data = {p['id']: {'name': en_title(p)[0], 'sub': en_title(p)[1], 'item': en_title(p)[0] + ' (PDF)',
                     'price': p['price'], 'value': p.get('value'), 'img': img(p),
                     'meta': (f'{len(p["books"])} books · ' if p['kind'] == 'bundle' else '') + f'{p["pages"]} pages · printable PDF · puzzles in Italian'}
           for p in products}

PP_STYLE = '''<style>
  .pp-note { max-width: 62ch; color: var(--ink-soft); }
  .pp-badges { display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 22px; font-weight: 700; }
  .pp-badges span { background: var(--surface-2, #f3f5fa); border-radius: 999px; padding: 6px 14px; }
  .book-card h3 a { cursor: pointer; }
  dialog.pp { width: min(94vw, 520px); max-height: 94vh; border: 0; border-radius: 18px; padding: 0;
    background: var(--bg, #fff); color: var(--ink); box-shadow: 0 24px 60px rgba(0,0,0,.45); }
  dialog.pp::backdrop { background: rgba(11,19,38,.75); }
  .pp-in { padding: 26px 24px 22px; position: relative; }
  .pp-x { position: absolute; top: 10px; right: 10px; width: 44px; height: 44px; border-radius: 50%; border: 0;
    background: #14213d; color: #fff; font-size: 26px; line-height: 44px; cursor: pointer; }
  .pp-x:focus-visible, .pp-btn:focus-visible { outline: 3px solid #ffc83d; outline-offset: 2px; }
  .pp-head { display: flex; gap: 16px; align-items: flex-start; margin: 0 40px 18px 0; }
  .pp-head img { width: 92px; height: auto; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,.18); flex: none; }
  .pp-head h2 { font-size: 1.4rem; margin: 0 0 4px; }
  .pp-head p { margin: 0; color: var(--ink-soft); font-size: 1rem; }
  .pp-price { font-size: 2.4rem; font-weight: 800; margin: 0 0 16px; }
  .pp-price s { font-size: 1.2rem; font-weight: 400; color: var(--ink-soft); margin-left: 8px; }
  .pp-btn { display: flex; align-items: center; justify-content: center; gap: 10px; width: 100%; border: 0; cursor: pointer;
    font: inherit; font-size: 1.3rem; font-weight: 700; padding: 16px 20px; border-radius: 12px; margin: 0 0 12px; }
  .pp-btn.paypal { background: #ffc439; color: #111; }
  .pp-btn.paypal b { color: #003087; font-style: italic; font-size: 1.45rem; }
  .pp-btn.paypal b i { color: #009cde; }
  .pp-btn.card { background: #2c2e2f; color: #fff; }
  .pp-btn:hover { filter: brightness(1.05); }
  .pp-small { font-size: .98rem; color: var(--ink-soft); text-align: center; margin: 4px 0 0; }
</style>'''

PP_JS = '''<script>
  var PP = __DATA__;
  var ppHash = location.hash.slice(1);
  (function () {
    var dlg = document.getElementById('pp-dialog'), form = document.getElementById('pp-form'), opener = null;
    function open(id, from) {
      var p = PP[id]; if (!p) return;
      opener = from || null;
      dlg.querySelector('[data-pp-img]').src = p.img;
      dlg.querySelector('[data-pp-name]').textContent = p.name;
      dlg.querySelector('[data-pp-sub]').textContent = p.meta;
      dlg.querySelector('[data-pp-price]').innerHTML = '$' + p.price + (p.value ? ' <s>$' + p.value + '</s>' : '');
      form.item_name.value = p.item; form.item_number.value = id; form.amount.value = p.price + '.00';
      if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
      history.replaceState(null, '', location.pathname + location.search + '#' + id);
    }
    function close() { if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); }
    dlg.addEventListener('close', function () {
      history.replaceState(null, '', location.pathname + location.search);
      if (opener) opener.focus();
    });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) close(); });
    dlg.querySelector('.pp-x').addEventListener('click', close);
    document.querySelectorAll('[data-catalog] .book-card').forEach(function (c) {
      var a = c.querySelector('[data-pp]');
      c.style.cursor = 'pointer';
      c.addEventListener('click', function (e) { e.preventDefault(); open(a.getAttribute('data-pp'), a); });
    });
    form.querySelectorAll('button[data-landing]').forEach(function (b) {
      b.addEventListener('click', function () { form.landing_page.value = b.getAttribute('data-landing'); });
    });
    if (ppHash && PP[ppHash]) window.addEventListener('load', function () { open(ppHash); });
  })();
</script>'''

def hidden(n, v=''): return f'<input type="hidden" name="{n}" value="{e(v)}">'

pp_form = ''.join([
    hidden('cmd', '_xclick'), hidden('business', PAYPAL_EMAIL), hidden('item_name'), hidden('item_number'),
    hidden('amount'), hidden('currency_code', 'USD'), hidden('quantity', '1'), hidden('no_shipping', '1'),
    hidden('no_note', '1'), hidden('charset', 'utf-8'), hidden('lc', 'US'), hidden('landing_page', 'login'),
    hidden('return', SITE + '/paypal-thank-you'), hidden('cancel_return', SITE + '/paypal'), hidden('rm', '1'),
])

paypal_main = f'''{PP_STYLE}
<section>
  <div class="container">
    <h1>Shop with PayPal</h1>
    <p class="lead pp-note">The same large print Italian puzzle books and bundles, paid securely through PayPal. Pay with your PayPal account, or with a debit or credit card without creating an account. Every book is a printable PDF with full solutions.</p>
    <div class="pp-badges" aria-label="Payment options"><span>PayPal</span><span>Visa</span><span>Mastercard</span><span>American Express</span><span>Discover</span></div>
    <div class="filter-group" role="group" aria-label="Filter by puzzle type"><span class="label">Puzzle type:</span>{chips}</div>
    <p class="result-count" data-result-count aria-live="polite"></p>
    <div class="book-grid" data-catalog>
{chr(10).join(pp_card(p) for p in sorted(products, key=lambda p: p['price']))}
    </div>
  </div>
</section>
<dialog class="pp" id="pp-dialog" aria-labelledby="pp-title">
  <div class="pp-in">
    <button class="pp-x" type="button" aria-label="Close checkout">&times;</button>
    <div class="pp-head"><img data-pp-img src="" alt="" width="{IMG_W}" height="{IMG_H}"><div><h2 id="pp-title" data-pp-name></h2><p data-pp-sub></p></div></div>
    <p class="pp-price" data-pp-price></p>
    <form id="pp-form" action="{PAYPAL_URL}" method="post">
      {pp_form}
      <button class="pp-btn paypal" type="submit" data-landing="login">Pay with <b>Pay<i>Pal</i></b></button>
      <button class="pp-btn card" type="submit" data-landing="billing">&#128179; Debit or credit card</button>
    </form>
    <p class="pp-small">&#128274; You'll finish on PayPal's secure checkout. Card payments don't need a PayPal account.</p>
  </div>
</dialog>
{PP_JS.replace('__DATA__', json.dumps(pp_data, ensure_ascii=False))}'''

pp_page = page('/paypal', None, 'Shop with PayPal',
    'Large print Italian puzzle books and bundles. Pay with PayPal or a debit or credit card.',
    img(singles[0]), None, paypal_main).replace('<meta property="og:type"', NOINDEX + '<meta property="og:type"', 1)
open(os.path.join(PUB, 'paypal.html'), 'w', encoding='utf-8').write(pp_page)

thanks_main = '''<section>
  <div class="container" style="max-width:720px;padding-top:40px;padding-bottom:60px">
    <h1>Thank you for your order!</h1>
    <p class="lead">Your PayPal payment went through. PayPal has emailed you a receipt.</p>
    <p>We'll send your PDF to the email address on your PayPal payment. If it hasn't arrived soon, check your spam folder or <a href="/contact">contact us</a> with your PayPal transaction ID and we'll sort it out.</p>
    <p style="margin-top:28px"><a class="btn btn-accent" href="/paypal">Back to the shop</a></p>
  </div>
</section>'''
open(os.path.join(PUB, 'paypal-thank-you.html'), 'w', encoding='utf-8').write(
    page('/paypal-thank-you', None, 'Thank you for your order', 'Thank you for your order.', img(singles[0]), None, thanks_main)
    .replace('<meta property="og:type"', NOINDEX + '<meta property="og:type"', 1))
print('built paypal.html and paypal-thank-you.html')
