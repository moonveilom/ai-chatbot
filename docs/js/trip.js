/* Part 1, Frontend: CloudMate's face and the route of each message */
const mood = m => document.body.dataset.mood = m;   // sleepy, happy, thinking or sad; style.css draws the face
const IDLE_NOTE = "Say something and I will show you where your message goes.";
const packet = $("packet"), still = matchMedia("(prefers-reduced-motion: reduce)");
let tripNo = 0;
const active = id => document.querySelectorAll(".stop").forEach(s => s.classList.toggle("active", s.id === id));
const time = (id, t) => $(id).querySelector(".time").textContent = t;
function fly(wire, back, ms, no) {
  if (still.matches) return Promise.resolve();
  const p = $(wire), len = p.getTotalLength(), t0 = performance.now();
  return new Promise(done => {
    const timer = setTimeout(done, ms + 300);   // hidden tabs pause animation frames
    (function step(now) {
      if (no !== tripNo) { clearTimeout(timer); return done(); }
      const k = Math.min(1, Math.max(0, (now - t0) / ms)), e = k * k * (3 - 2 * k), q = p.getPointAtLength(len * (back ? 1 - e : e));
      packet.setAttribute("transform", `translate(${q.x} ${q.y})`);
      if (k < 1) requestAnimationFrame(step); else { clearTimeout(timer); done(); }
    })(t0);
  });
}
async function depart() {
  const no = ++tripNo;
  ["sBrowser", "sRender", "sGemini", "sSupabase"].forEach(s => time(s, ""));
  packet.setAttribute("visibility", still.matches ? "hidden" : "visible");
  $("tripNote").textContent = "Off it goes! I am asking Gemini for you."; mood("thinking");
  active("sBrowser"); await fly("w1", false, 700, no); if (no !== tripNo) return;
  active("sRender"); await fly("w2", false, 800, no); if (no !== tripNo) return;
  active("sGemini"); packet.setAttribute("visibility", "hidden");
}
async function arrive(d, total) {
  mood("happy");
  const no = ++tripNo, known = d.gemini_ms != null, net = known ? Math.max(0, total - d.gemini_ms - d.db_ms) : null;
  time("sBrowser", secs(total) + " in total");
  if (known) { time("sGemini", secs(d.gemini_ms)); time("sSupabase", d.saved ? secs(d.db_ms) : "not saved"); time("sRender", secs(net)); }
  $("tripNote").textContent = known
    ? `I am back! Gemini took ${secs(d.gemini_ms)}, ${d.saved ? "saving took " + secs(d.db_ms) : "the chat was not saved"}, and the network and Render took ${secs(net)}.`
    : `Round trip: ${secs(total)}.`;
  packet.setAttribute("visibility", still.matches ? "hidden" : "visible");
  const legs = [["w2", true, "sRender"]];
  if (!known || d.saved) legs.push(["w3", false, "sSupabase"], ["w3", true, "sRender"]);
  legs.push(["w1", true, "sBrowser"]);
  for (const [w, back, stop] of legs) { await fly(w, back, 450, no); if (no !== tripNo) return; active(stop); }
  packet.setAttribute("visibility", "hidden"); active("");
}
function lost() { mood("sad"); tripNo++; active(""); packet.setAttribute("visibility", "hidden"); $("tripNote").textContent = "Your message got lost on the way. Try sending it again."; }
function resetTrip() { mood("happy"); tripNo++; active(""); packet.setAttribute("visibility", "hidden"); ["sBrowser", "sRender", "sGemini", "sSupabase"].forEach(s => time(s, "")); $("tripNote").textContent = IDLE_NOTE; }
