/* Part 2, Backend API: sends messages to the backend and shows the answers */
const IDEAS = ["What is cloud computing?", "Compare IaaS, PaaS and SaaS", "Docker nədir? Sadə dildə izah et"];
const newId = () => crypto.randomUUID ? crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2);
let state = { id: newId(), turns: [] }, busy = false;
try { const s = JSON.parse(sessionStorage.getItem("cloudmate")); if (s && Array.isArray(s.turns)) state = s; } catch {}
const keep = () => { try { sessionStorage.setItem("cloudmate", JSON.stringify(state)); } catch {} };
const down = () => chat.scrollTop = chat.scrollHeight;

function row(kind, text) {
  const r = make("div", "row " + kind), b = make("div", "body");
  if (kind === "bot") b.innerHTML = markdown(text); else b.textContent = text;
  r.append(b); chat.append(r); down(); return r;
}
function answer(t) {
  const r = row("bot", t.text), f = make("div", "foot"), c = make("button", "", "Copy");
  c.type = "button";
  c.onclick = async () => { try { await navigator.clipboard.writeText(t.text); c.textContent = "Copied"; } catch { c.textContent = "Copy failed"; } setTimeout(() => c.textContent = "Copy", 1500); };
  f.append(c); if (t.model) f.append(make("span", "", t.model)); if (t.ms) f.append(make("span", "", secs(t.ms)));
  r.append(f); down();
}
function draw() {
  chat.replaceChildren();
  if (!state.turns.length) {
    const h = make("div", "hello"), list = make("div", "ideas");
    for (const q of IDEAS) { const b = make("button", "", q); b.type = "button"; b.onclick = () => send(q); list.append(b); }
    h.append(make("h1", "", "Hi, I'm CloudMate! What shall we talk about?"), make("p", "", "I live in the cloud. Every time you write to me, I show you which services your message visits and how long each one takes. English and Azerbaijani both work."), list);
    chat.append(h); chat.scrollTop = 0;
  }
  for (const t of state.turns) t.role === "user" ? row("me", t.text) : answer(t);
}
async function send(text, retry) {
  text = text.trim(); if (!text || busy) return;
  busy = true; $("send").disabled = $("fresh").disabled = true;
  chat.querySelector(".hello")?.remove(); chat.querySelectorAll(".fail").forEach(e => e.remove());
  if (!retry) row("me", text);
  const wait = make("div", "row"); wait.append(make("div", "foot", "CloudMate is thinking")); chat.append(wait); down();
  const slow = setTimeout(() => wait.firstChild.textContent = "Still working. If the server was asleep, the first answer can take about a minute.", 8000);
  const t0 = performance.now(), stop = new AbortController(), limit = setTimeout(() => stop.abort(), 130000);
  depart();
  try {
    let res;
    try {
      res = await fetch(API_URL + "/chat", { method: "POST", signal: stop.signal, headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, session_id: state.id, history: state.turns.slice(-10).map(t => ({ role: t.role, text: t.text.slice(0, 4000) })) }) });
    } catch { throw new Error("The server could not be reached. Check your connection and try again."); }
    const d = await res.json().catch(() => ({}));
    if (!res.ok || !d.reply) { if (res.status >= 500) gemini = false; throw new Error(typeof d.detail === "string" ? d.detail : `The server returned an error (${res.status}). Try again.`); }
    const ms = performance.now() - t0, turn = { role: "bot", text: d.reply, model: d.model, ms };
    wait.remove(); answer(turn); state.turns.push({ role: "user", text }, turn); keep();
    gemini = true; setStatus("ok", "Online"); arrive(d, ms);
  } catch (e) {
    wait.remove(); lost();
    const r = row("fail", e.message), again = make("button", "again", "Try again");
    again.type = "button"; again.style.alignSelf = "flex-start"; again.onclick = () => send(text, true); r.append(again); down();
  } finally {
    clearTimeout(slow); clearTimeout(limit); busy = false; $("send").disabled = $("fresh").disabled = false;
    if (matchMedia("(hover: hover)").matches) input.focus();
  }
}
const grow = () => { input.style.height = "auto"; input.style.height = input.scrollHeight + "px"; };
input.oninput = grow;
input.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("form").requestSubmit(); } };
$("form").onsubmit = e => { e.preventDefault(); if (busy) return; const t = input.value; input.value = ""; grow(); send(t); };
$("fresh").onclick = () => { state = { id: newId(), turns: [] }; keep(); draw(); resetTrip(); input.focus(); };
