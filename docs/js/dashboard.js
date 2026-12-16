/* Part 4, Database: the dashboard */
let token = "", logs = [];   // the token stays in memory only and is gone after a reload
async function admin(path) {
  let r;
  try { r = await fetch(API_URL + path, { headers: { "X-Admin-Token": token } }); } catch { throw new Error("The server could not be reached, or the token contains unsupported characters."); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(r.status === 401 ? "Wrong token. Use the ADMIN_TOKEN value from Render." : typeof d.detail === "string" ? d.detail : `The server returned an error (${r.status}). Check Render Logs.`);
  return d;
}
const dayKey = d => new Date(d).toLocaleDateString("en-CA", { timeZone: "Asia/Baku" });
async function loadDash() {
  $("dashErr").textContent = ""; $("signIn").disabled = $("refresh").disabled = true; $("signIn").textContent = "Signing in";
  try {
    const [s, l] = await Promise.all([admin("/admin/stats"), admin("/admin/logs?limit=100")]);
    logs = l;
    const daily = s.daily || [6, 5, 4, 3, 2, 1, 0].map(i => { const date = dayKey(Date.now() - i * 864e5); return { date, count: logs.filter(x => dayKey(x.created_at) === date).length }; });
    $("nTotal").textContent = s.total_requests; $("nToday").textContent = daily[6].count;
    const ms = logs.map(x => x.response_ms).filter(x => x != null);
    $("nAvg").parentNode.hidden = !ms.length; if (ms.length) $("nAvg").textContent = secs(ms.reduce((a, b) => a + b, 0) / ms.length);
    const max = Math.max(1, ...daily.map(d => d.count));
    $("bars").replaceChildren(...daily.map(d => { const c = make("div"), b = make("i"); b.style.height = d.count / max * 165 + "px"; c.title = `${d.date}: ${d.count} questions`; c.append(make("span", "", d.count), b); return c; }));
    $("days").replaceChildren(...daily.map(d => make("span", "", new Date(d.date + "T00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }))));
    $("rows").replaceChildren(...logs.map(x => {
      const tr = make("tr"), clip = t => { const td = make("td"); td.append(make("div", "clip", t || "")); return td; };
      tr.append(make("td", "nw", new Date(x.created_at).toLocaleString("en-GB", { timeZone: "Asia/Baku", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })), clip(x.user_message), clip(x.bot_reply), make("td", "nw", x.model || "Not recorded"), make("td", "nw", secs(x.response_ms) || "Not recorded"));
      return tr;
    }));
    $("signForm").hidden = true; $("panel").hidden = false;
  } catch (e) { $("dashErr").textContent = e.message; }
  $("signIn").disabled = $("refresh").disabled = false; $("signIn").textContent = "Sign in";
}
$("signForm").onsubmit = e => { e.preventDefault(); token = $("token").value.trim(); loadDash(); };
$("refresh").onclick = loadDash;
$("signOut").onclick = () => { token = ""; logs = []; $("token").value = ""; $("rows").replaceChildren(); $("panel").hidden = true; $("signForm").hidden = false; };
$("csv").onclick = () => {
  const cell = v => { v = String(v ?? ""); if (/^[=+\-@\t\r]/.test(v)) v = "'" + v; return '"' + v.replace(/"/g, '""') + '"'; };   // the ' stops Excel running text as a formula
  const keys = ["created_at", "session_id", "user_message", "bot_reply", "model", "response_ms"];
  const a = make("a"); a.href = URL.createObjectURL(new Blob(["﻿" + [keys, ...logs.map(x => keys.map(k => x[k]))].map(r => r.map(cell).join(",")).join("\r\n")], { type: "text/csv" }));
  a.download = "cloudmate-questions.csv"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
