// Relais du coach IA : garde la clé Groq secrète (variable GROQ_API_KEY de Cloudflare)
// et n'accepte que les demandes venant de l'appli.
const ORIGINS = ["https://remvan5917.github.io"];
const MODELS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"];
const MAX_CHARS = 60000; // taille totale maximale d'une demande (le coach voit tout son agenda)

const json = (data, status, headers) => new Response(JSON.stringify(data), { status, headers: { ...headers, "Content-Type": "application/json" } });

// Agenda abonné : l'appli dépose les séances calculées dans Firestore (equipes/<code>/reglages/agenda),
// le relais les publie au format agenda (.ics). Lecture seule, protégée par le code secret d'équipe.
const FB_PROJECT = "parcours-gpx-2027";
const FB_WEB_KEY = "AIzaSyDwb_C6B_LDUCgiY_r6ljIChmZzo_9dkJ8"; // clé web Firebase (publique par nature, déjà dans config.js)
const icsEsc = t => String(t || "").replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
function fold(line){ const enc = new TextEncoder(), out = []; let cur = "", n = 0, lim = 75; for (const ch of line){ const b = enc.encode(ch).length; if (n + b > lim){ out.push(cur); cur = " "; n = 1; lim = 75; } cur += ch; n += b; } out.push(cur); return out.join("\r\n"); }
async function agenda(team){
  const r = await fetch(`https://firestore.googleapis.com/v1/projects/${FB_PROJECT}/databases/(default)/documents/equipes/${team}/reglages/agenda?key=${FB_WEB_KEY}`);
  let data = {alarm: 30, ev: []};
  if (r.ok){ const d = await r.json(); try { data = JSON.parse(d.fields.json.stringValue); } catch (e) {} }
  const alarm = Math.min(240, Math.max(0, Number(data.alarm) || 30));
  const stamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  const L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Athena//Entrainement//FR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    "X-WR-CALNAME:Athéna · entraînement", "X-WR-TIMEZONE:Europe/Paris", "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"];
  const addD = (d, n) => { const x = new Date(d + "T12:00:00Z"); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  (Array.isArray(data.ev) ? data.ev : []).slice(0, 600).forEach((e, i) => {
    if (e.allDay && /^\d{4}-\d{2}-\d{2}$/.test(e.d)){ // bande « Semaine A / B » sur toute la semaine
      L.push("BEGIN:VEVENT", `UID:${e.d.replace(/-/g, "")}-sem-${team.slice(0, 6)}@parcours`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${e.d.replace(/-/g, "")}`,
        `DTEND;VALUE=DATE:${addD(e.d, Math.min(7, Number(e.days) || 1)).replace(/-/g, "")}`, fold("SUMMARY:" + icsEsc(e.t)), fold("DESCRIPTION:" + icsEsc(e.desc)), "TRANSP:TRANSPARENT", "END:VEVENT");
      return;
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(e.d) || !/^\d{2}:\d{2}$/.test(e.h)) return;
    const [hh, mm] = e.h.split(":").map(Number), dur = Math.min(240, Number(e.dur) || 60);
    const endMin = hh * 60 + mm + dur, eh = Math.min(23, Math.floor(endMin / 60)), em = endMin >= 24 * 60 ? 59 : endMin % 60;
    const day = e.d.replace(/-/g, "");
    L.push("BEGIN:VEVENT", `UID:${day}-${e.h.replace(":", "")}-${i}-${team.slice(0, 6)}@parcours`, `DTSTAMP:${stamp}`,
      `DTSTART:${day}T${e.h.replace(":", "")}00`, `DTEND:${day}T${String(eh).padStart(2, "0")}${String(em).padStart(2, "0")}00`,
      fold("SUMMARY:" + icsEsc(e.t)), fold("DESCRIPTION:" + icsEsc(e.desc)));
    if (alarm > 0) L.push("BEGIN:VALARM", "ACTION:DISPLAY", fold("DESCRIPTION:" + icsEsc(e.t)), `TRIGGER:-PT${alarm}M`, "END:VALARM");
    L.push("END:VEVENT");
  });
  L.push("END:VCALENDAR");
  return new Response(L.join("\r\n") + "\r\n", { headers: { "Content-Type": "text/calendar; charset=utf-8", "Cache-Control": "public, max-age=900", "Access-Control-Allow-Origin": "*" } });
}

// ===================== Google Agenda (connexion directe) =====================
// La personne autorise une fois l'appli sur son compte Google ; le relais crée un agenda
// « Athéna · entraînement » et y écrit les séances (avec rappels), puis le tient à jour
// tout seul (toutes les 15 min, et juste après chaque changement dans l'appli).
// Secrets Cloudflare : GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET. Stockage : KV « GKV ».
const G_SCOPE = "https://www.googleapis.com/auth/calendar.app.created"; // une seule autorisation : pas de case à cocher chez Google
const G_CALLBACK = "https://parcours-coach.remyvancoppenolle.workers.dev/google/callback";
const APP_URL = "https://remvan5917.github.io/parcours/index.html";
const CAL_API = "https://www.googleapis.com/calendar/v3";
const TEAM_RE = /^[a-z0-9]{20,40}$/;
const b64url = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
async function sign(env, msg){
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(env.GOOGLE_CLIENT_SECRET), {name: "HMAC", hash: "SHA-256"}, false, ["sign"]);
  return b64url(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(msg)));
}
async function evId(team, key){
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(team + "|" + key));
  return "ath" + [...new Uint8Array(h)].slice(0, 16).map(b => b.toString(16).padStart(2, "0")).join(""); // base32hex valide
}
const back = q => Response.redirect(APP_URL + "?google=" + q + "#plan", 302);
const parisToday = () => new Intl.DateTimeFormat("en-CA", {timeZone: "Europe/Paris"}).format(new Date());
async function gToken(env, refresh){
  const r = await fetch("https://oauth2.googleapis.com/token", {method: "POST", headers: {"Content-Type": "application/x-www-form-urlencoded"},
    body: new URLSearchParams({client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, refresh_token: refresh, grant_type: "refresh_token"})});
  const d = await r.json().catch(() => ({}));
  return r.ok ? d.access_token : (d.error === "invalid_grant" ? "REVOKED" : null);
}
async function gStart(env, team, nom){
  if (!env.GOOGLE_CLIENT_ID || !env.GOOGLE_CLIENT_SECRET || !env.GKV) return new Response("La connexion Google n'est pas encore configurée.", {status: 503, headers: {"Content-Type": "text/plain; charset=utf-8"}});
  if (!TEAM_RE.test(team || "")) return back("erreur");
  const n = b64url(new TextEncoder().encode(String(nom || "").trim().slice(0, 30)));
  const exp = Date.now() + 15 * 60000, state = `${team}.${exp}.${n}.${await sign(env, team + "." + exp + "." + n)}`;
  const u = new URL("https://accounts.google.com/o/oauth2/v2/auth");
  Object.entries({client_id: env.GOOGLE_CLIENT_ID, redirect_uri: G_CALLBACK, response_type: "code", scope: G_SCOPE, access_type: "offline", prompt: "consent select_account", state}).forEach(([k, v]) => u.searchParams.set(k, v));
  return Response.redirect(u.toString(), 302);
}
async function gCallback(env, url, ctx){
  const [team, exp, n, sig] = (url.searchParams.get("state") || "").split(".");
  if (!TEAM_RE.test(team || "") || !(Number(exp) > Date.now()) || sig !== await sign(env, team + "." + exp + "." + n)) return back("erreur");
  let nom = ""; try { nom = new TextDecoder().decode(Uint8Array.from(atob((n || "").replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0))); } catch (e) {}
  if (url.searchParams.get("error") || !url.searchParams.get("code")) return back("refus");
  const r = await fetch("https://oauth2.googleapis.com/token", {method: "POST", headers: {"Content-Type": "application/x-www-form-urlencoded"},
    body: new URLSearchParams({code: url.searchParams.get("code"), client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, redirect_uri: G_CALLBACK, grant_type: "authorization_code"})});
  const t = await r.json().catch(() => ({}));
  if (!r.ok || !t.refresh_token) return back("erreur");
  if (!String(t.scope || "").includes("calendar.app.created")) return back("case");
  const H = {Authorization: "Bearer " + t.access_token, "Content-Type": "application/json"};
  const canUse = async c => c && (await fetch(`${CAL_API}/calendars/${encodeURIComponent(c)}`, {headers: H})).ok;
  // même compte déjà connecté ? (son agenda Athéna lui est accessible) → on le reprend, sinon nouvel agenda
  let key = null, cal = null, map = {}, prev = null;
  for (const k of await teamKeys(env, team)){
    const st = JSON.parse(await env.GKV.get(k) || "null");
    if (st && await canUse(st.cal)){ prev = st; cal = st.cal; map = st.map || {}; key = k.split(":").length === 3 ? k : null; if (!key){ await env.GKV.delete(k); } break; }
  }
  if (!key) key = `g:${team}:${[...crypto.getRandomValues(new Uint8Array(6))].map(b => b.toString(16).padStart(2, "0")).join("")}`;
  if (!cal){
    const c = await fetch(`${CAL_API}/calendars`, {method: "POST", headers: H, body: JSON.stringify({summary: "Athéna · entraînement", description: "Séances préparées par Athéna. Mis à jour automatiquement : modifie ton planning dans l'appli, pas ici.", timeZone: "Europe/Paris"})});
    if (!c.ok) return back("erreur");
    cal = (await c.json()).id;
  }
  const label = nom || (prev && (prev.label || prev.email)) || "";
  await env.GKV.put(key, JSON.stringify({refresh: t.refresh_token, cal, map, label, lastAt: 0, pending: true, at: Date.now()}));
  ctx.waitUntil(gSyncKey(env, key, team, true));
  return back("ok");
}
async function gBatch(token, ops){
  const res = [];
  for (let i = 0; i < ops.length; i += 50){
    const part = ops.slice(i, i + 50), b = "athena_" + crypto.randomUUID();
    const body = part.map((o, j) => `--${b}\r\nContent-Type: application/http\r\nContent-ID: <it${j}>\r\n\r\n${o.method} ${o.path} HTTP/1.1\r\n` +
      (o.body ? `Content-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(o.body)}\r\n` : "\r\n")).join("") + `--${b}--`;
    const r = await fetch("https://www.googleapis.com/batch/calendar/v3", {method: "POST", headers: {Authorization: "Bearer " + token, "Content-Type": "multipart/mixed; boundary=" + b}, body});
    const txt = await r.text(), st = {};
    for (const m of txt.matchAll(/Content-ID:\s*<response-it(\d+)>[\s\S]*?HTTP\/1\.1 (\d{3})/gi)) st[m[1]] = Number(m[2]);
    part.forEach((o, j) => res.push(st[j] || (r.ok ? 0 : r.status)));
  }
  return res;
}
async function gSyncKey(env, k, team, force){
  const st = JSON.parse(await env.GKV.get(k) || "null");
  if (!st || st.revoked) return {connected: !!st, revoked: !!(st && st.revoked)};
  const r = await fetch(`https://firestore.googleapis.com/v1/projects/${FB_PROJECT}/databases/(default)/documents/equipes/${team}/reglages/agenda?key=${FB_WEB_KEY}`);
  if (!r.ok) return {connected: true, error: "agenda introuvable"};
  const doc = await r.json(), at = Number((doc.fields.at || {}).integerValue || (doc.fields.at || {}).doubleValue || 0);
  if (!force && at && st.lastAt === at && !st.pending) return {connected: true, upToDate: true};
  let data = {alarm: 30, ev: []}; try { data = JSON.parse(doc.fields.json.stringValue); } catch (e) {}
  const token = await gToken(env, st.refresh);
  if (token === "REVOKED"){ st.revoked = true; await env.GKV.put(k, JSON.stringify(st)); return {connected: true, revoked: true}; }
  if (!token) return {connected: true, error: "jeton"};
  const alarm = Math.min(240, Math.max(0, Number(data.alarm) || 30)), want = {};
  const addD = (d, n) => { const x = new Date(d + "T12:00:00Z"); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  for (const e of (Array.isArray(data.ev) ? data.ev : []).slice(0, 600)){
    if (e.allDay && /^\d{4}-\d{2}-\d{2}$/.test(e.d)){
      const key = `${e.d}|semaine|${String(e.t || "").slice(0, 40)}`;
      const body = {summary: String(e.t || "Semaine"), description: String(e.desc || ""), start: {date: e.d}, end: {date: addD(e.d, Math.min(7, Number(e.days) || 1))},
        transparency: "transparent", colorId: /^Concours/.test(e.t) ? "5" : e.wk === "B" ? "7" : e.wk === "A" ? "10" : "8", reminders: {useDefault: false}, status: "confirmed"};
      want[key] = {body, hash: JSON.stringify(body).length + ":" + [...JSON.stringify(body)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 0)};
      continue;
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(e.d) || !/^\d{2}:\d{2}$/.test(e.h)) continue;
    const [hh, mm] = e.h.split(":").map(Number), endMin = Math.min(23 * 60 + 59, hh * 60 + mm + Math.min(240, Number(e.dur) || 60));
    const key = `${e.d}|${e.h}|${String(e.t || "").slice(0, 80)}`;
    const body = {summary: String(e.t || "Séance"), description: String(e.desc || ""),
      start: {dateTime: `${e.d}T${e.h}:00`, timeZone: "Europe/Paris"},
      end: {dateTime: `${e.d}T${String(Math.floor(endMin / 60)).padStart(2, "0")}:${String(endMin % 60).padStart(2, "0")}:00`, timeZone: "Europe/Paris"},
      reminders: alarm > 0 ? {useDefault: false, overrides: [{method: "popup", minutes: alarm}]} : {useDefault: false}, status: "confirmed"};
    body.colorId = e.love ? "11" : e.wk === "B" ? "7" : "10"; // rouge (Tomate) = Kedi ♥ Rémy · vert (Basilic) = sport semaine A · bleu (Paon) = sport semaine B — jamais de violet (ses rdv perso)
    want[key] = {body, hash: JSON.stringify(body).length + ":" + [...JSON.stringify(body)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) | 0, 0)};
  }
  const calP = `/calendar/v3/calendars/${encodeURIComponent(st.cal)}/events`, today = parisToday(), ops = [];
  for (const [key, w] of Object.entries(want)){
    if (st.map[key] === w.hash) continue;
    const id = await evId(team, key);
    ops.push(st.map[key] ? {key, kind: "upd", method: "PUT", path: `${calP}/${id}`, body: w.body, hash: w.hash, id}
                         : {key, kind: "ins", method: "POST", path: calP, body: {id, ...w.body}, hash: w.hash, id});
  }
  for (const key of Object.keys(st.map)) if (!want[key] && key.slice(0, 10) >= today) ops.push({key, kind: "del", method: "DELETE", path: `${calP}/${await evId(team, key)}`});
  const apply = (o, code) => {
    if (o.kind === "del"){ if (code < 300 || code === 404 || code === 410) delete st.map[o.key]; return null; }
    if (code >= 200 && code < 300){ st.map[o.key] = o.hash; return null; }
    if (o.kind === "ins" && code === 409) return {...o, kind: "upd", method: "PUT", path: `${calP}/${o.id}`, body: Object.fromEntries(Object.entries(o.body).filter(([k]) => k !== "id"))};
    if (o.kind === "upd" && (code === 404 || code === 410)) return {...o, kind: "ins", method: "POST", path: calP, body: {id: o.id, ...o.body}};
    return "fail";
  };
  // envoi par paquets de 50, progression enregistrée après chaque paquet : si le relais est coupé,
  // la mise à jour automatique (toutes les 15 min) reprend là où il s'est arrêté
  const save = () => env.GKV.put(k, JSON.stringify(st));
  if (ops.length){ st.pending = true; await save(); }
  let todo = ops, fails = 0;
  for (let round = 0; round < 2 && todo.length; round++){
    const next = [];
    for (let i = 0; i < todo.length; i += 50){
      const chunk = todo.slice(i, i + 50), codes = await gBatch(token, chunk);
      chunk.forEach((o, j) => { const x = apply(o, codes[j]); if (x === "fail") fails++; else if (x) next.push(x); });
      await save();
      if (i + 50 < todo.length) await new Promise(z => setTimeout(z, 800));
    }
    todo = next;
  }
  st.lastAt = at; st.pending = fails + todo.length > 0; st.synced = Date.now();
  await save();
  return {connected: true, changed: ops.length, pending: st.pending};
}
async function teamKeys(env, team){
  const list = await env.GKV.list({prefix: "g:" + team});
  return list.keys.map(x => x.name).filter(n => n === "g:" + team || n.startsWith(`g:${team}:`));
}
async function gSync(env, team, force){
  const out = [];
  for (const k of await teamKeys(env, team)) out.push(await gSyncKey(env, k, team, force).catch(() => ({error: "échec"})));
  return {accounts: out.length, changed: out.reduce((n, x) => n + (x.changed || 0), 0), pending: out.some(x => x.pending)};
}
async function gStatus(env, team){
  const accounts = [];
  for (const k of await teamKeys(env, team)){
    const st = JSON.parse(await env.GKV.get(k) || "null"); if (!st) continue;
    accounts.push({id: k.split(":")[2] || "", email: st.label || st.email || "", synced: st.synced || null, pending: !!st.pending, revoked: !!st.revoked});
  }
  return {configured: true, connected: accounts.length > 0, accounts};
}
async function gOff(env, team, id){
  const k = id ? `g:${team}:${id}` : "g:" + team;
  if (!/^[a-z0-9-]{0,16}$/.test(id || "")) return {error: "compte invalide"};
  const st = JSON.parse(await env.GKV.get(k) || "null");
  if (st){
    const token = st.revoked ? null : await gToken(env, st.refresh);
    if (token && token !== "REVOKED"){
      await fetch(`${CAL_API}/calendars/${encodeURIComponent(st.cal)}`, {method: "DELETE", headers: {Authorization: "Bearer " + token}});
      await fetch("https://oauth2.googleapis.com/revoke?token=" + encodeURIComponent(st.refresh), {method: "POST"});
    }
    await env.GKV.delete(k);
  }
  return gStatus(env, team);
}

// ===================== Notifications (Web Push, iPhone 16.4+ appli installée) =====================
// Abonnements dans KV « p:<équipe>:<id> ». Messages du matin (7 h 30) et du soir (21 h 30), heure de Paris,
// écrits à partir de son agenda réel (reglages/agenda) et de ce qu'elle a coché (reglages/fait).
const VAPID_PUBLIC = "BCt4b4Gz4ZS1cPCbPoJ3il-rMBm4hf1DzBLM4HRg771tf_KfiSUXjb3pjHBurWpZ4BM5r5OUWKEWwfRzxX2U1mU";
const b64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const cat = (...a) => { const n = a.reduce((x, y) => x + y.length, 0), o = new Uint8Array(n); let i = 0; for (const x of a){ o.set(x, i); i += x.length; } return o; };
const te = new TextEncoder();
async function hmac(key, data){ const k = await crypto.subtle.importKey("raw", key, {name: "HMAC", hash: "SHA-256"}, false, ["sign"]); return new Uint8Array(await crypto.subtle.sign("HMAC", k, data)); }
async function vapidAuth(env, endpoint){
  const jwk = JSON.parse(env.VAPID_PRIVATE_JWK), key = await crypto.subtle.importKey("jwk", jwk, {name: "ECDSA", namedCurve: "P-256"}, false, ["sign"]);
  const head = b64url(te.encode(JSON.stringify({typ: "JWT", alg: "ES256"}))), aud = new URL(endpoint).origin;
  const body = b64url(te.encode(JSON.stringify({aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: "mailto:remyvancoppenolle@gmail.com"})));
  const sig = await crypto.subtle.sign({name: "ECDSA", hash: "SHA-256"}, key, te.encode(head + "." + body));
  return `vapid t=${head}.${body}.${b64url(sig)}, k=${VAPID_PUBLIC}`;
}
// chiffrement aes128gcm (RFC 8291)
async function encryptPush(sub, payload){
  const ua = b64u(sub.keys.p256dh), auth = b64u(sub.keys.auth);
  const as = await crypto.subtle.generateKey({name: "ECDH", namedCurve: "P-256"}, true, ["deriveBits"]);
  const asPub = new Uint8Array(await crypto.subtle.exportKey("raw", as.publicKey));
  const uaKey = await crypto.subtle.importKey("raw", ua, {name: "ECDH", namedCurve: "P-256"}, false, []);
  const ecdh = new Uint8Array(await crypto.subtle.deriveBits({name: "ECDH", public: uaKey}, as.privateKey, 256));
  const prkKey = await hmac(auth, ecdh);
  const ikm = (await hmac(prkKey, cat(te.encode("WebPush: info\0"), ua, asPub, new Uint8Array([1])))).slice(0, 32);
  const salt = crypto.getRandomValues(new Uint8Array(16)), prk = await hmac(salt, ikm);
  const cek = (await hmac(prk, cat(te.encode("Content-Encoding: aes128gcm\0"), new Uint8Array([1])))).slice(0, 16);
  const nonce = (await hmac(prk, cat(te.encode("Content-Encoding: nonce\0"), new Uint8Array([1])))).slice(0, 12);
  const k = await crypto.subtle.importKey("raw", cek, {name: "AES-GCM"}, false, ["encrypt"]);
  const ct = new Uint8Array(await crypto.subtle.encrypt({name: "AES-GCM", iv: nonce}, k, cat(te.encode(payload), new Uint8Array([2]))));
  return cat(salt, new Uint8Array([0, 0, 16, 0]), new Uint8Array([asPub.length]), asPub, ct);
}
async function sendPush(env, sub, msg){
  const body = await encryptPush(sub, JSON.stringify(msg));
  const r = await fetch(sub.endpoint, {method: "POST", headers: {Authorization: await vapidAuth(env, sub.endpoint), TTL: "43200", Urgency: "normal", "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream"}, body});
  return r.status;
}
const parisNow = () => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", {timeZone: "Europe/Paris", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false}).formatToParts(new Date()).map(x => [x.type, x.value])); return {day: `${p.year}-${p.month}-${p.day}`, h: Number(p.hour) % 24, m: Number(p.minute)}; };
const addDay = (d, n) => { const x = new Date(d + "T12:00:00Z"); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
const hTxt = h => { const [a, b] = String(h || "").split(":"); return a ? (+a) + " h" + (b && b !== "00" ? " " + b : "") : ""; };
async function fsDoc(team, name){
  const r = await fetch(`https://firestore.googleapis.com/v1/projects/${FB_PROJECT}/databases/(default)/documents/equipes/${team}/reglages/${name}?key=${FB_WEB_KEY}`);
  if (!r.ok) return null;
  const val = v => { const k = Object.keys(v)[0], x = v[k]; if (k === "mapValue") return Object.fromEntries(Object.entries(x.fields || {}).map(([a, b]) => [a, val(b)])); if (k === "arrayValue") return (x.values || []).map(val); if (k === "integerValue") return Number(x); return x; };
  const d = await r.json(); return Object.fromEntries(Object.entries(d.fields || {}).map(([a, b]) => [a, val(b)]));
}
const ROUT = {susp: "suspensions", pompes: "pompes", poignets: "poignets"};
async function buildMsg(team, when){
  const {day} = parisNow(), ag = await fsDoc(team, "agenda"), fait = (await fsDoc(team, "fait")) || {}, prof = (await fsDoc(team, "profil")) || {};
  let ev = []; try { ev = JSON.parse(ag.json).ev || []; } catch (e) {}
  const sport = d => ev.filter(e => e.d === d && !e.allDay && e.sport !== false && !e.love), F = d => fait[d] || {};
  const done = (d, e) => e.k ? !!F(d)[e.k] : false;
  const out = [];
  if (when === "matin"){
    const today = ev.filter(e => e.d === day && !e.allDay).map(e => `${hTxt(e.h)} ${e.t.replace(/^.*? · (?=Course|Parcours|Tests|Test|Gym|Krav|Jujitsu|Freeletics|Navettes|Renfo|Simulation)/, "")}${e.love ? "" : ""}`);
    out.push(today.length ? "Aujourd'hui : " + today.join(", ") + "." : "Pas de séance prévue aujourd'hui : profite, et pense à ta routine.");
    const y = addDay(day, -1), miss = sport(y).filter(e => e.k && !done(y, e));
    if (miss.length) out.push(`Hier, pas coché : ${miss.map(e => e.t.split(" · ").slice(-1)[0]).join(", ")}.`);
    ev.filter(e => e.allDay && /^Concours/.test(e.t) && e.d >= day && e.d <= addDay(day, 7)).forEach(e => out.push(e.t.replace("Concours · ", "") + " le " + e.d.split("-").reverse().slice(0, 2).join("/") + "."));
    if (!prof.inscrit && day <= "2027-01-18"){ const left = Math.round((new Date("2027-01-18T12:00:00Z") - new Date(day + "T12:00:00Z")) / 864e5); if (left <= 45) out.push(`Inscription au concours : plus que ${left} jour${left > 1 ? "s" : ""}.`); }
    return {title: "Bonjour, le point d'Athéna", body: out.join(" "), url: "./index.html#accueil"};
  }
  const todo = sport(day).filter(e => e.k && !done(day, e) && (e.h || "") < "21:00");
  if (todo.length) out.push(`Tu as fait ${todo.map(e => e.t.split(" · ").slice(-1)[0].toLowerCase()).join(" et ")} ? Coche-la dans l'appli, ou dis à Athéna ce qui a changé.`);
  const left = Object.keys(ROUT).filter(k => !F(day)["routine:" + k]);
  if (left.length && left.length < 3) out.push(`Ta routine : il reste ${left.map(k => ROUT[k]).join(", ")}.`);
  else if (left.length === 3) out.push("Ta routine de 10 minutes t'attend : suspensions, pompes, poignets.");
  if (!out.length) return {title: "Athéna", body: "Journée complète : tout est coché. Bravo, repose-toi bien.", url: "./index.html#accueil"};
  const tm = sport(addDay(day, 1)).filter(e => (e.h || "") < "11:00");
  if (tm.length) out.push(`Demain ${hTxt(tm[0].h)} : prépare tes affaires ce soir.`);
  return {title: "Athéna", body: out.join(" "), url: "./index.html#accueil"};
}
async function pushRound(env){
  const {day, h, m} = parisNow(), when = h === 7 && m >= 30 && m < 45 ? "matin" : h === 21 && m >= 30 && m < 45 ? "soir" : null;
  if (!when) return;
  const list = await env.GKV.list({prefix: "p:"}), cache = {};
  for (const k of list.keys){
    const st = JSON.parse(await env.GKV.get(k.name) || "null"); if (!st || !st.sub) continue;
    if (st.prefs && st.prefs[when] === false) continue;
    if ((st.last || {})[when] === day) continue;
    const team = k.name.split(":")[1];
    const msg = cache[team + when] || (cache[team + when] = await buildMsg(team, when));
    const code = await sendPush(env, st.sub, msg).catch(() => 0);
    if (code === 404 || code === 410){ await env.GKV.delete(k.name); continue; }
    st.last = Object.assign({}, st.last, {[when]: day}); st.code = code; await env.GKV.put(k.name, JSON.stringify(st));
  }
}
async function pushApi(env, path, b){
  const team = String(b.equipe || "");
  if (!TEAM_RE.test(team)) return {error: "code invalide"};
  if (!env.VAPID_PRIVATE_JWK) return {configured: false};
  // un événement de l'équipe : « elle a fini sa séance » (vers le téléphone de Rémy) ou « un mot de Rémy » (vers le sien)
  if (path === "/push/evenement"){
    const cible = b.cible === "mots" || b.cible === "seances" ? b.cible : null; if (!cible) return {error: "cible"};
    if (env.LIMITER){ const {success} = await env.LIMITER.limit({key: "ev:" + team}); if (!success) return {error: "trop"}; }
    const title = String(b.title || "Athéna").slice(0, 60), body = String(b.body || "").slice(0, 300);
    const list = await env.GKV.list({prefix: `p:${team}:`}); let n = 0;
    for (const k of list.keys){
      const st = JSON.parse(await env.GKV.get(k.name) || "null"); if (!st || !st.sub || !(st.prefs && st.prefs[cible] === true)) continue;
      const code = await sendPush(env, st.sub, {title, body, url: cible === "mots" ? "./index.html#accueil" : "./index.html#coach"}).catch(() => 0);
      if (code === 404 || code === 410) await env.GKV.delete(k.name); else n++;
    }
    return {ok: true, n};
  }
  if (path === "/push/abonner"){
    const sub = b.sub; if (!sub || !/^https:\/\//.test(sub.endpoint || "") || !sub.keys || !sub.keys.p256dh || !sub.keys.auth) return {error: "abonnement invalide"};
    const id = (await evId("push", sub.endpoint)).slice(3, 15), k = `p:${team}:${id}`, old = JSON.parse(await env.GKV.get(k) || "null") || {};
    await env.GKV.put(k, JSON.stringify(Object.assign(old, {sub: {endpoint: sub.endpoint, keys: {p256dh: sub.keys.p256dh, auth: sub.keys.auth}}, prefs: Object.assign({matin: true, soir: true}, old.prefs, b.prefs || {}), at: Date.now()})));
    return {ok: true, id};
  }
  const id = String(b.id || ""); if (!/^[0-9a-f]{12}$/.test(id)) return {error: "id invalide"};
  const k = `p:${team}:${id}`, st = JSON.parse(await env.GKV.get(k) || "null");
  if (path === "/push/retirer"){ await env.GKV.delete(k); return {ok: true}; }
  if (!st) return {error: "inconnu"};
  if (path === "/push/prefs"){ st.prefs = Object.assign({matin: true, soir: true}, st.prefs, b.prefs || {}); await env.GKV.put(k, JSON.stringify(st)); return {ok: true, prefs: st.prefs}; }
  if (path === "/push/test"){ const msg = b.quoi === "soir" || b.quoi === "matin" ? await buildMsg(team, b.quoi) : {title: "Athéna", body: "Les notifications marchent : je te tiendrai au courant de ta journée.", url: "./index.html#accueil"}; return {status: await sendPush(env, st.sub, msg), msg}; }
  return {error: "inconnu"};
}
// ===================== Dictée (reconnaissance vocale Groq Whisper) =====================
async function transcribe(env, req, cors){
  const type = (req.headers.get("Content-Type") || "audio/webm").split(";")[0];
  if (!/^audio\//.test(type)) return json({error: {message: "format audio attendu"}}, 400, cors);
  const buf = await req.arrayBuffer();
  if (buf.byteLength > 6 * 1024 * 1024) return json({error: {message: "message trop long (2 minutes max)"}}, 413, cors);
  const ext = /mp4|m4a|aac/.test(type) ? "m4a" : /ogg/.test(type) ? "ogg" : /wav/.test(type) ? "wav" : /mpeg|mp3/.test(type) ? "mp3" : "webm";
  const fd = new FormData();
  fd.append("file", new Blob([buf], {type}), "voix." + ext); fd.append("model", "whisper-large-v3-turbo"); fd.append("language", "fr"); fd.append("response_format", "json");
  const r = await fetch("https://api.groq.com/openai/v1/audio/transcriptions", {method: "POST", headers: {Authorization: "Bearer " + env.GROQ_API_KEY}, body: fd});
  return new Response(await r.text(), {status: r.status, headers: {...cors, "Content-Type": "application/json"}});
}

// ===================== Voix d'Athéna (ElevenLabs) =====================
// Une vraie voix, jouée comme un fichier audio (marche aussi iPhone en mode silencieux). Clé : secret ELEVENLABS_API_KEY.
// Voix : secret facultatif ATHENA_VOICE_ID (sinon une voix féminine de base). Les phrases déjà dites sont gardées en cache.
async function parler(env, req, cors, ctx){
  if (!env.ELEVENLABS_API_KEY && !env.AI) return json({configured: false}, 503, cors);
  let b = {}; try { b = await req.json(); } catch (e) {}
  const texte = String(b.texte || "").replace(/\s+/g, " ").trim().slice(0, 1500);
  if (!texte) return json({error: {message: "texte vide"}}, 400, cors);
  const eleven = !!env.ELEVENLABS_API_KEY, voice = eleven ? (env.ATHENA_VOICE_ID || "EXAVITQu4vr4xnSDxMaL") : "melotts-fr", model = eleven ? (env.ATHENA_VOICE_MODEL || "eleven_v4_turbo") : "melotts";
  const key = new Request("https://athena-voix.cache/" + (await evId("voix", voice + "|" + model + "|" + texte)));
  const cache = caches.default, hit = await cache.match(key);
  if (hit){ const h = new Headers(hit.headers); Object.entries(cors).forEach(([k, v]) => h.set(k, v)); return new Response(hit.body, {status: 200, headers: h}); }
  if (!eleven){
    // voix gratuite : Workers AI MeloTTS en français (réponse : audio MP3 en base64)
    let out;
    try { out = await env.AI.run("@cf/myshell-ai/melotts", {prompt: texte, lang: "fr"}); }
    catch (e) { return json({error: {message: "voix indisponible : " + String(e.message || e).slice(0, 160)}}, 502, cors); }
    const b64 = out && (out.audio || out.result && out.result.audio);
    if (!b64) return json({error: {message: "voix vide"}}, 502, cors);
    const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0)), type = bytes[0] === 0x52 && bytes[1] === 0x49 ? "audio/wav" : "audio/mpeg";
    ctx.waitUntil(cache.put(key, new Response(bytes, {headers: {"Content-Type": type, "Cache-Control": "public, max-age=2592000"}})));
    return new Response(bytes, {status: 200, headers: {...cors, "Content-Type": type}});
  }
  const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${encodeURIComponent(voice)}?output_format=mp3_44100_64`, {
    method: "POST", headers: {"Content-Type": "application/json", "xi-api-key": env.ELEVENLABS_API_KEY, Accept: "audio/mpeg"},
    body: JSON.stringify({text: texte, model_id: model, language_code: "fr", voice_settings: {stability: 0.5, similarity_boost: 0.8, style: 0.2, use_speaker_boost: true, speed: 1.03}})});
  if (!r.ok){ let d = ""; try { d = JSON.stringify((await r.json()).detail || ""); } catch (e) {} return json({error: {message: "voix " + r.status + " " + d.slice(0, 160)}}, r.status === 401 || r.status === 402 ? r.status : 502, cors); }
  const buf = await r.arrayBuffer();
  ctx.waitUntil(cache.put(key, new Response(buf, {headers: {"Content-Type": "audio/mpeg", "Cache-Control": "public, max-age=2592000"}})));
  return new Response(buf, {status: 200, headers: {...cors, "Content-Type": "audio/mpeg"}});
}

export default {
  async scheduled(event, env, ctx) {
    if (env.GKV && env.VAPID_PRIVATE_JWK) ctx.waitUntil(pushRound(env).catch(() => {}));
    if (!env.GKV || !env.GOOGLE_CLIENT_ID) return;
    const list = await env.GKV.list({prefix: "g:"});
    for (const k of list.keys) ctx.waitUntil(gSyncKey(env, k.name, k.name.slice(2).split(":")[0], false).catch(() => {}));
  },
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (req.method === "GET"){
      const m = url.pathname.match(/^\/agenda\/([a-z0-9]{20,40})\.ics$/);
      if (m) return agenda(m[1]);
      if (url.pathname === "/google/start") return gStart(env, url.searchParams.get("equipe"), url.searchParams.get("nom"));
      if (url.pathname === "/google/callback") return gCallback(env, url, ctx);
      return new Response("Relais du coach Parcours.", { status: 404 });
    }
    const origin = req.headers.get("Origin") || "";
    const cors = {
      "Access-Control-Allow-Origin": ORIGINS.includes(origin) ? origin : ORIGINS[0],
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin",
    };
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    if (req.method !== "POST" || !ORIGINS.includes(origin)) return json({ error: { message: "interdit" } }, 403, cors);
    if (url.pathname === "/parler"){
      const LIM = env.VOIXLIM || env.LIMITER; if (LIM) { const { success } = await LIM.limit({ key: (req.headers.get("CF-Connecting-IP") || "?") + ":parler" }); if (!success) return json({ error: { message: "trop de demandes" } }, 429, cors); }
      return parler(env, req, cors, ctx);
    }
    if (url.pathname === "/voix"){
      if (env.LIMITER) { const { success } = await env.LIMITER.limit({ key: (req.headers.get("CF-Connecting-IP") || "?") + ":voix" }); if (!success) return json({ error: { message: "trop de messages vocaux" } }, 429, cors); }
      return transcribe(env, req, cors);
    }
    if (url.pathname.startsWith("/push/")){
      let b = {}; try { b = await req.json(); } catch (e) {}
      return json(await pushApi(env, url.pathname, b), 200, cors);
    }
    if (url.pathname.startsWith("/google/")){
      if (!env.GKV || !env.GOOGLE_CLIENT_ID) return json({ configured: false }, 200, cors);
      let b = {}; try { b = await req.json(); } catch (e) {}
      const team = String(b.equipe || "");
      if (!TEAM_RE.test(team)) return json({ error: { message: "code invalide" } }, 400, cors);
      if (url.pathname === "/google/sync") return json(await gSync(env, team, !!b.force), 200, cors);
      if (url.pathname === "/google/off") return json(await gOff(env, team, String(b.compte || "")), 200, cors);
      if (url.pathname === "/google/status") return json(await gStatus(env, team), 200, cors);
      return json({ error: { message: "inconnu" } }, 404, cors);
    }
    if (!env.GROQ_API_KEY) return json({ error: { message: "clé Groq absente du relais" } }, 500, cors);

    // limite de débit gérée par Cloudflare (partagée entre toutes les instances) : 12 demandes par minute et par adresse
    const ip = req.headers.get("CF-Connecting-IP") || "?";
    if (env.LIMITER) { const { success } = await env.LIMITER.limit({ key: ip }); if (!success) return json({ error: { message: "trop de questions" } }, 429, cors); }

    let body;
    try { body = await req.json(); } catch (e) { return json({ error: { message: "requête invalide" } }, 400, cors); }
    const model = MODELS.includes(body.model) ? body.model : MODELS[0];
    const messages = (Array.isArray(body.messages) ? body.messages : []).slice(-16).map(m => ({
      role: ["system", "user", "assistant"].includes(m.role) ? m.role : "user",
      content: String(m.content || "").slice(0, 40000),
    }));
    if (!messages.length) return json({ error: { message: "message vide" } }, 400, cors);
    if (messages.reduce((n, m) => n + m.content.length, 0) > MAX_CHARS) return json({ error: { message: "demande trop longue" } }, 413, cors);
    const out = { model, messages, temperature: 0.6, max_tokens: Math.min(Number(body.max_tokens) || 500, 1500) };
    if (model.startsWith("openai/gpt-oss")) out.reasoning_effort = "low";
    if (model.startsWith("qwen/")) out.reasoning_format = "hidden";

    const r = await fetch("https://api.groq.com/openai/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: "Bearer " + env.GROQ_API_KEY },
      body: JSON.stringify(out),
    });
    return new Response(await r.text(), { status: r.status, headers: { ...cors, "Content-Type": "application/json" } });
  },
};
