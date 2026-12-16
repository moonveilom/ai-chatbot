/* Part 1, Frontend: shared helpers and switching between the three pages */
const API_URL = "https://ai-chatbot-nv6a.onrender.com";

const $ = id => document.getElementById(id);
const chat = $("chat"), input = $("msg");
const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const secs = ms => ms == null ? "" : ms < 1000 ? Math.round(ms) + " ms" : (ms / 1000).toFixed(1) + " s";

/* Pages */
function show(id) {
  document.querySelectorAll(".view").forEach(v => v.hidden = v.id !== id);
  document.querySelectorAll("nav button").forEach(b => b.dataset.view === id ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  if (id === "howView") checkHealth();
  if (id === "chatView") chat.scrollTop = chat.scrollHeight;
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => show(b.dataset.view));
