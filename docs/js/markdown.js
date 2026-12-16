/* Part 3, AI: shows Gemini's formatting. Everything is escaped first, then only our own tags are added */
const esc = s => s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const inline = s => s.split(/(`[^`]+`)/).map((p, i) => i % 2 ? `<code>${p.slice(1, -1)}</code>`
  : p.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/(^|\s)\*([^*\s][^*]*)\*/g, "$1<em>$2</em>")).join("");
function markdown(src) {
  return esc(src).split("```").map((block, i) => {
    if (i % 2) return `<pre><code>${block.replace(/^[\w+#-]*\n/, "").trimEnd()}</code></pre>`;
    let html = "", list = "", para = [];
    const flush = () => { if (para.length) html += `<p>${para.join("<br>")}</p>`; para = []; };
    const close = () => { if (list) html += `</${list}>`; list = ""; };
    for (const line of block.split("\n")) {
      let m;
      if (!line.trim()) flush();
      else if (m = line.match(/^#{1,6}\s+(.+)/)) { flush(); close(); html += `<h3>${inline(m[1])}</h3>`; }
      else if (m = line.match(/^\s*(?:[-*•]|(\d+)[.)])\s+(.+)/)) {
        flush(); const t = m[1] ? "ol" : "ul";
        if (list !== t) { close(); html += m[1] ? `<ol start="${m[1]}">` : "<ul>"; list = t; }
        html += `<li>${inline(m[2])}</li>`;
      } else { close(); para.push(inline(line)); }
    }
    flush(); close(); return html;
  }).join("");
}
