"""Build Party Talk.

  python build.py            -> writes index.html (Claude artifact page) and site/index.html (Vercel site); docs/ is only a redirect for the old GitHub Pages link
  python build.py --test     -> also loads the site in headless Edge and prints a RESULT line (errs=[] means OK)
  python build.py --assets   -> also re-renders site/ icons and the link-preview image with headless Edge
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, 'site')
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
SITE_URL = 'https://ambienthours.vercel.app/'
DESC = 'Trivia, icebreakers, deeper questions, playlists and talk for Ambient Hours Sunday nights.'
BG = '#1e1533'

def read(path):
    with open(os.path.join(ROOT, path), encoding='utf8') as f:
        return f.read()

def write(path, text):
    path = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        f.write(text)

def edge(args, timeout=90):
    return subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--hide-scrollbars'] + args,
                          capture_output=True, text=True, encoding='utf8', timeout=timeout).stdout

def file_url(path):
    return 'file:///' + path.replace('\\', '/')

# 1. the artifact page: content only (the Artifact tool adds the document skeleton)
page = read('app.html').replace('@@TRIVIA@@', read('trivia.txt'))
write('index.html', page)

# 2. the website: move <title>, font links into a real <head>
body = page
pre, rest = body.split('<style>', 1)
fonts = [l for l in pre.splitlines() if l.startswith('<link')]
body = '<style>' + rest
head = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Party Talk</title>
<meta name="description" content="{DESC}">
<meta name="theme-color" content="{BG}">
<meta name="color-scheme" content="dark">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Party Talk">
<meta name="format-detection" content="telephone=no">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" href="icon-192.png">
<link rel="manifest" href="manifest.webmanifest">
<meta property="og:type" content="website">
<meta property="og:title" content="Party Talk">
<meta property="og:description" content="{DESC}">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:image" content="{SITE_URL}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{chr(10).join(fonts)}
<style>html,body{{margin:0;background:{BG}}}[hidden]{{display:none!important}}img{{max-width:100%}}</style>
</head>
<body>
'''
site = head + body + '\n</body>\n</html>\n'
write('site/index.html', site)
write('docs/.nojekyll', '')
REDIRECT = '<!doctype html><meta charset="utf-8"><title>Party Talk</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=' + SITE_URL + '"><link rel="canonical" href="' + SITE_URL + '"><script>location.replace("' + SITE_URL + '"+location.hash)</script><p>Party Talk has moved to <a href="' + SITE_URL + '">' + SITE_URL + '</a></p>\n'
# the old GitHub Pages link (served from docs/) only forwards to the passcode-protected Vercel site
write('docs/index.html', REDIRECT)
write('docs/404.html', REDIRECT)
write('site/manifest.webmanifest', json.dumps({
    'name': 'Party Talk', 'short_name': 'Party Talk', 'start_url': './', 'scope': './',
    'display': 'standalone', 'background_color': BG, 'theme_color': BG,
    'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
              {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'}]}, indent=2))
print('built index.html, site/ and the docs/ redirect')

# 3. icons and link preview, drawn as HTML and screenshotted
if '--assets' in sys.argv:
    HEART = 'M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11z'
    fonts_tag = '<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Figtree:wght@400;500&display=swap" rel="stylesheet">'
    # headless Edge's viewport can be wider than --window-size, so every size is in exact pixels
    icon = lambda n: f'''<!doctype html><meta charset=utf8><style>html,body{{margin:0;overflow:hidden}}.i{{position:absolute;left:0;top:0;width:{n}px;height:{n}px;background:radial-gradient({n*.7:.0f}px {n*.7:.0f}px at 25% 20%,#4a2a50,transparent 70%),radial-gradient({n*.7:.0f}px {n*.7:.0f}px at 80% 85%,#26305e,transparent 70%),{BG}}}svg{{position:absolute;left:{n*.2:.0f}px;top:{n*.2:.0f}px;width:{n*.6:.0f}px;height:{n*.6:.0f}px}}</style>
<div class="i"><svg viewBox="0 0 24 24"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eea0c6"/><stop offset=".55" stop-color="#b49ef2"/><stop offset="1" stop-color="#93a9f5"/></linearGradient></defs><path fill="url(#g)" d="{HEART}"/></svg></div>'''
    og = f'''<!doctype html><meta charset=utf8>{fonts_tag}<style>html,body{{margin:0;width:1200px;height:630px;overflow:hidden;background:radial-gradient(600px 420px at 12% 10%,#4a2a50,transparent 70%),radial-gradient(640px 460px at 92% 95%,#26305e,transparent 70%),{BG};color:#e9e1f6;font-family:Figtree,sans-serif}}
.w{{position:absolute;inset:0;display:grid;place-items:center;text-align:center}}h1{{margin:0;font:400 190px/0.9 "Instrument Serif",Georgia,serif;letter-spacing:-.03em}}p{{margin:22px 0 0;font-size:30px;color:#ad9fc8}}b{{color:#b49ef2;font-weight:500}}
.h{{position:absolute}}.mk{{position:absolute;top:44px;left:56px;font-size:26px;color:#ad9fc8}}</style>
<div class="mk"><b style="color:#e9e1f6">ambient hours</b> presents</div>
<svg class="h" style="left:150px;top:150px;width:46px" viewBox="0 0 24 24"><path fill="#eea0c6" d="{HEART}"/></svg>
<svg class="h" style="left:1000px;top:440px;width:64px" viewBox="0 0 24 24"><path fill="#93a9f5" d="{HEART}"/></svg>
<svg class="h" style="left:960px;top:120px;width:30px" viewBox="0 0 24 24"><path fill="#b49ef2" d="{HEART}"/></svg>
<div class="w"><div><h1>party talk</h1><p>trivia, prompts, songs and talk for <b>sunday nights</b></p></div></div>'''
    tmp = os.path.join(ROOT, '.render')
    os.makedirs(tmp, exist_ok=True)
    for name, html, w, h in [('icon-512.png', icon(512), 512, 512), ('icon-192.png', icon(192), 192, 192),
                             ('apple-touch-icon.png', icon(180), 180, 180), ('og.png', og, 1200, 630)]:
        src = os.path.join(tmp, name + '.html')
        with open(src, 'w', encoding='utf8') as f:
            f.write(html)
        edge([f'--screenshot={os.path.join(DOCS, name)}', f'--window-size={w},{h}', '--virtual-time-budget=4000', file_url(src)])
        print('rendered', name, os.path.exists(os.path.join(DOCS, name)))
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)

# 4. smoke test: every tab, the decks, the board, no script errors
if '--test' in sys.argv:
    probe = ('<script>setTimeout(()=>{document.getElementById("go").click();setTimeout(()=>{'
             'for(const t of ["ice","deep","music","chat","trivia"])document.querySelector("[data-tab="+t+"]").click();'
             'document.getElementById("iceCard").click();'
             'document.title="RESULT errs="+JSON.stringify(window.__errs)'
             '+" introOpen="+document.getElementById("intro").classList.contains("open")'
             '+" cats="+document.querySelectorAll(".cat").length'
             '+" q="+(document.querySelector("#tcard .q")||{}).textContent},300)},300)</script>')
    test = site.replace('<style>html,body', '<script>window.__errs=[];addEventListener("error",e=>__errs.push(e.message+" @"+e.lineno))</script><style>html,body', 1)
    test = test.replace('</body>', probe + '</body>')
    tpath = os.path.join(DOCS, '.test.html')
    with open(tpath, 'w', encoding='utf8') as f:
        f.write(test)
    out = edge(['--virtual-time-budget=3000', '--dump-dom', file_url(tpath)])
    os.remove(tpath)
    i = out.find('<title>RESULT')
    print(out[i + 7:out.find('</title>', i)] if i >= 0 else 'NO RESULT (script likely crashed before the probe ran)')
