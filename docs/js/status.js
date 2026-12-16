/* Part 6, Monitoring: the status light and the "Right now" column */
let gemini = null;   // result of the last real answer in this tab
function setStatus(cls, text) { $("status").children[0].className = "dot " + cls; $("status").children[1].textContent = text; }
function light(id, cls, text) { const s = make("span", "state"); s.append(make("span", "dot " + cls), text); $(id).replaceChildren(s); }
async function checkHealth() {
  $("check").disabled = true;
  light("hRender", "", "Checking"); light("hSupabase", "", "Checking");
  light("hGemini", gemini == null ? "" : gemini ? "ok" : "bad", gemini == null ? "Send a message to test" : gemini ? "Answered your last message" : "Last message failed");
  const slow = setTimeout(() => { setStatus("", "Waking up, up to a minute"); if (!busy) mood("sleepy"); light("hRender", "", "Waking up"); }, 3000);
  try {
    const t = performance.now();
    let r = await fetch(API_URL + "/health"), d = {};
    if (r.ok) d = await r.json(); else r = await fetch(API_URL + "/");
    if (!r.ok) throw 0;
    setStatus("ok", "Online"); if (!busy) mood("happy"); light("hRender", "ok", "Online, " + secs(performance.now() - t));
    if (d.database == null) light("hSupabase", "", "Not reported"); else light("hSupabase", d.database ? "ok" : "bad", d.database ? "Connected" : "Not connected");
  } catch { setStatus("bad", "Offline"); if (!busy) mood("sad"); light("hRender", "bad", "No response"); light("hSupabase", "", "Unknown"); }
  clearTimeout(slow); $("check").disabled = false;
}
$("check").onclick = checkHealth;
