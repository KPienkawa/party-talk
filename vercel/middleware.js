// Vercel Routing Middleware: name + 4-digit passcode gate in front of the whole site.
// The code lives only in the PARTY_CODE environment variable on Vercel (never in this repo, which is public).
// Signing in sets an HttpOnly cookie holding a hash of the code (so changing the code signs everyone out),
// plus a readable pt_name cookie with the guest's name (the app uses it as their Talk name).
// Guest names are recorded in Upstash Redis (env KV_REST_API_URL / KV_REST_API_TOKEN, added when the
// database is connected to the project in the Vercel dashboard) so every device can fill "Tonight's guests".
// Without the database, sign-in still works and /guests returns an empty list.
// The link-preview image and home-screen icons stay public so texted links still show a preview.

export const config = {
  matcher: ['/((?!og\\.png|icon-192\\.png|icon-512\\.png|apple-touch-icon\\.png|manifest\\.webmanifest|favicon\\.ico).*)'],
};

const COOKIE = 'pt_pass';
const YEAR = 60 * 60 * 24 * 365;
const NIGHT_MS = 12 * 60 * 60 * 1000; // a guest counts for "tonight" for 12 hours after arriving

const cleanName = s => String(s || '').replace(/[\u0000-\u001f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 40);
const attr = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

async function passFor(code) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('ambienthours-party-talk|' + code));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
}

function cookie(req, name) {
  for (const part of (req.headers.get('cookie') || '').split(';')) {
    const i = part.indexOf('=');
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return '';
}

async function redis(cmd) {
  const url = process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL;
  const tok = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN;
  if (!url || !tok) return null;
  try {
    const r = await fetch(url, { method: 'POST', headers: { authorization: 'Bearer ' + tok }, body: JSON.stringify(cmd) });
    return r.ok ? (await r.json()).result : null;
  } catch (e) { return null; }
}

// one hash field per guest, so many people signing in at once never overwrite each other
const recordGuest = name => name ? redis(['HSET', 'guests', name.toLowerCase(), JSON.stringify({ name, ts: Date.now() })]) : null;

async function tonightsGuests() {
  const flat = await redis(['HGETALL', 'guests']);
  if (!Array.isArray(flat)) return { ok: false, names: [] };
  const list = [];
  for (let i = 1; i < flat.length; i += 2) {
    try { const g = JSON.parse(flat[i]); if (Date.now() - g.ts < NIGHT_MS) list.push(g); } catch (e) {}
  }
  return { ok: true, names: list.sort((a, b) => a.ts - b.ts).map(g => cleanName(g.name)).filter(Boolean) };
}

const page = (wrong, name) => `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Party Talk</title>
<meta name="theme-color" content="#1e1533"><meta name="color-scheme" content="dark">
<meta name="robots" content="noindex">
<meta property="og:title" content="Party Talk"><meta property="og:image" content="https://ambienthours.vercel.app/og.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="Party Talk">
<link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/manifest.webmanifest">
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Figtree:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:#1e1533;color:#e9e1f6;font:16px/1.5 Figtree,system-ui,sans-serif;-webkit-text-size-adjust:100%}
body{min-height:100vh;min-height:100svh;display:grid;place-items:center;padding:72px 24px 24px;background:radial-gradient(50vmax 40vmax at 12% 10%,#3e2442,transparent 70%),radial-gradient(55vmax 45vmax at 90% 92%,#232b52,transparent 70%),#1e1533}
.mark{position:absolute;top:calc(env(safe-area-inset-top,0px) + 24px);left:max(5vw,20px);font-size:15px;color:#ad9fc8}
.mark b{color:#e9e1f6;font-weight:600}
main{text-align:center;width:100%;max-width:360px}
h1{margin:0;font:400 clamp(64px,18vw,104px)/.9 "Instrument Serif",Georgia,serif;letter-spacing:-.03em}
p{margin:14px 0 0;color:#ad9fc8}
form{margin-top:24px;display:grid;gap:14px;text-align:left}
label{display:block;font-size:14px;font-weight:500;color:#ad9fc8;margin:0 0 6px 4px}
input{width:100%;color:#e9e1f6;background:#281d40;border:1px solid #41335d;border-radius:16px;font-family:Figtree,system-ui,sans-serif}
input:focus{outline:2px solid rgba(180,158,242,.5);outline-offset:2px}
#name{font-size:18px;font-weight:500;padding:14px 16px;min-height:56px}
#code{font-size:32px;font-weight:600;line-height:1;letter-spacing:.5em;text-indent:.5em;text-align:center;padding:14px 12px;min-height:64px${wrong ? ';border-color:#eea0c6' : ''}}
button{font:600 16px Figtree,system-ui,sans-serif;color:#1e1533;background:#b49ef2;border:0;border-radius:14px;min-height:52px;cursor:pointer;margin-top:4px}
.err{color:#eea0c6;font-weight:500}
</style></head>
<body>
<div class="mark"><b>ambient hours</b> presents</div>
<main>
<h1>party talk</h1>
<p>${wrong ? '<span class="err">That didn\'t work. Check the code and try again.</span>' : 'Add your name and the 4-digit party code.'}</p>
<form method="post" action="/login" autocomplete="off">
<div><label for="name">Your name</label><input name="name" id="name" maxlength="40" autocomplete="given-name" autocapitalize="words" value="${attr(name)}" required${name ? '' : ' autofocus'}></div>
<div><label for="code">Party code</label><input name="code" id="code" type="password" inputmode="numeric" pattern="[0-9]*" maxlength="4" required${name ? ' autofocus' : ''}></div>
<button type="submit">Come in</button>
</form>
</main>
<script>var c=document.getElementById('code'),n=document.getElementById('name');c.addEventListener('input',function(){c.value=c.value.replace(/\\D/g,'').slice(0,4);if(c.value.length===4&&n.value.trim())c.form.submit()});</script>
</body></html>`;

const html = (body, status) => new Response(body, {
  status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' },
});
const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
});

export default async function middleware(req) {
  const url = new URL(req.url);
  const code = (process.env.PARTY_CODE || '').trim();
  const good = code ? await passFor(code) : null;
  let who = '';
  try { who = cleanName(decodeURIComponent(cookie(req, 'pt_name'))); } catch (e) {}

  if (url.pathname === '/login' && req.method === 'POST') {
    let tried = '', name = '';
    try { const f = await req.formData(); tried = String(f.get('code') || '').trim(); name = cleanName(f.get('name')); } catch (e) {}
    if (good && tried === code && name) {
      await recordGuest(name);
      const h = new Headers({ location: '/', 'cache-control': 'no-store' });
      h.append('set-cookie', `${COOKIE}=${good}; Path=/; Max-Age=${YEAR}; HttpOnly; Secure; SameSite=Lax`);
      h.append('set-cookie', `pt_name=${encodeURIComponent(name)}; Path=/; Max-Age=${YEAR}; Secure; SameSite=Lax`);
      return new Response(null, { status: 303, headers: h });
    }
    await new Promise(r => setTimeout(r, 1200)); // slows down guessing
    return html(page(true, name || who), 401);
  }

  if (url.pathname === '/logout') {
    // pt_name is kept so the name is pre-filled next time
    return new Response(null, { status: 303, headers: {
      location: '/', 'cache-control': 'no-store', 'set-cookie': `${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax`,
    } });
  }

  // signed in with a name: let them through (devices signed in before names were asked see the form again)
  if (good && cookie(req, COOKIE) === good && who) {
    if (url.pathname === '/login') return new Response(null, { status: 303, headers: { location: '/' } });
    if (url.pathname === '/guests') {
      if (req.method === 'POST') await recordGuest(who); // returning guests check in each time they open the app
      return json(await tonightsGuests());
    }
    return new Response(null, { headers: { 'x-middleware-next': '1' } });
  }

  if (url.pathname === '/guests') return json({ error: 'sign in first' }, 401);
  return html(page(false, who), 401);
}
