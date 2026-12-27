const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
};
const names = {
  clean_control: "Clean control",
  table_arithmetic_bug: "Table arithmetic",
  split_leakage_bug: "Split leakage",
  figure_mismatch_bug: "Figure mismatch",
  insufficient_evidence_abstain: "Insufficient evidence",
};
let data,
  active,
  tab = "paper",
  page = 1,
  filter = "All",
  zoom = false,
  seq = 0;
const order = ["DISCREPANCY", "ABSTAIN", "PASS"];
async function api(path, opts) {
  const res = await fetch(path, opts);
  const out = await res.json();
  if (!res.ok) throw Error(out.detail || "Unable to load audit");
  return out;
}
function source() {
  const root = $("source");
  root.replaceChildren();
  root.className = active?.verdict || "ABSTAIN";
  $("prev").disabled = page <= 1;
  $("next").disabled = page >= data.pages.length;
  $("page").textContent = "Page " + page + " / " + data.pages.length;
  $("zoom").hidden = tab !== "paper";
  $("zoom").textContent = zoom ? "Fit page" : "Zoom in";
  for (const b of document.querySelectorAll("[data-id]"))
    b.classList.toggle("active", b.dataset.id === tab);
  if (tab === "paper") {
    const sheet = el("div", undefined, "sheet" + (zoom ? " large" : "")),
      img = el("img");
    img.alt = "Rendered preprint page " + page;
    img.src = "data:image/png;base64," + data.pages[page - 1];
    sheet.append(img);
    root.append(sheet);
    if (active?.page === page) {
      const [x, y, r, b] = active.bbox || [15, 60, 18, 940],
        marker = el("div", undefined, "marker");
      Object.assign(marker.style, {
        top: y / 10 + "%",
        left: x / 10 + "%",
        width: (r - x) / 10 + "%",
        height: (b - y) / 10 + "%",
      });
      sheet.append(marker);
      if (zoom)
        img.onload = () => {
          root.scrollTop = (y / 1000) * sheet.offsetHeight - 60;
        };
    }
  } else if (tab === "csv") {
    root.append(
      el(
        "p",
        data.rows.length + " of " + data.row_count + " rows · " + active.label,
      ),
    );
    const table = el("table"),
      keys = Object.keys(data.rows[0] || {});
    root.append(table);
    for (const row of [null, ...data.rows]) {
      const tr = el("tr");
      table.append(tr);
      for (const key of keys)
        tr.append(
          el(
            row ? "td" : "th",
            row ? row[key] : key,
            active.columns.includes(key) ? "marked" : "",
          ),
        );
    }
  } else {
    root.append(
      el("h3", "Split manifest"),
      el("pre", "Seeds   " + (data.seeds.join(", ") || "Missing")),
    );
    if (data.overlap.length)
      root.append(
        el("pre", "Repeated IDs   " + data.overlap.join(", "), "leak"),
      );
    const repeated = new Set(data.overlap);
    for (const [k, ids] of Object.entries(data.splits)) {
      const d = el("details");
      d.append(el("summary", k + " · " + ids.length + " IDs"));
      const p = el("pre");
      for (const id of ids.slice(0, 1000))
        p.append(el("span", id + " ", repeated.has(id) ? "leak" : ""));
      if (ids.length > 1000) p.append("…");
      d.append(p);
      root.append(d);
    }
  }
}
function findings() {
  $("filters").replaceChildren();
  for (const [id, name] of [
    ["All", "All"],
    ["DISCREPANCY", "Discrepancy"],
    ["ABSTAIN", "Abstain"],
    ["PASS", "Verified"],
  ]) {
    const b = el("button", name, id + (filter === id ? " active" : ""));
    b.append(el("b", id === "All" ? data.cards.length : data.counts[id] || 0));
    b.onclick = () => {
      filter = id;
      findings();
    };
    $("filters").append(b);
  }
  $("cards").replaceChildren();
  const list = data.cards.filter(
    (c) => filter === "All" || c.verdict === filter,
  );
  if (!list.length) $("cards").append(el("p", "No findings in this category."));
  for (const c of list) {
    const a = el(
      "article",
      undefined,
      c.verdict + (c === active ? " selected" : ""),
    );
    a.tabIndex = 0;
    const meta = el("div", undefined, "meta");
    meta.append(
      el("strong", c.verdict),
      el("span", c.rule_id),
      el("span", c.severity),
      el("span", "Page " + c.page + " · " + c.source_type),
    );
    const compare = el("div", undefined, "compare");
    for (const [label, v] of [
      ["Paper claim", c.extracted_claim],
      ["Recomputed from raw data", c.expected_from_data],
    ]) {
      const block = el("div");
      block.append(el("div", label, "eyebrow"), el("div", v, "num"));
      compare.append(block);
    }
    const proof = el("details");
    proof.append(
      el("summary", "Deterministic proof"),
      el("pre", c.raw_evidence),
      el("p", c.reproduce_hint),
    );
    a.append(meta, el("h3", c.label), compare, proof);
    const choose = () => {
      active = c;
      page = c.page;
      tab = c.tab === "splits" ? "splits" : c.bbox ? "paper" : c.tab;
      for (const node of $("cards").children)
        node.classList.toggle("selected", node === a);
      source();
    };
    a.onclick = choose;
    a.onkeydown = (e) => {
      if (e.key === "Enter" && e.target === a) choose();
    };
    $("cards").append(a);
  }
}
function show(d) {
  data = d;
  filter = "All";
  zoom = false;
  tab = "paper";
  data.cards.sort(
    (a, b) => order.indexOf(a.verdict) - order.indexOf(b.verdict),
  );
  active = data.cards[0];
  page = active.page;
  const live = d.name === "live",
    r = d.receipt;
  $("verify").hidden = live;
  $("sample").value = live ? "" : d.name;
  $("mode").textContent = live ? "Live Direct" : "Verified Preload";
  $("model").textContent = d.model + " (Nebius Token Factory Direct)";
  $("receipt").textContent =
    (d.counts.DISCREPANCY || 0) +
    " discrepancies / " +
    (d.counts.ABSTAIN || 0) +
    " abstain / " +
    (d.counts.PASS || 0) +
    " passed  ·  " +
    r.seconds.toFixed(3) +
    " s  /  " +
    r.input +
    " in + " +
    r.output +
    " out  /  $" +
    r.usd;
  $("status").textContent = live
    ? "Live receipt · usage cost before tax"
    : "Original run receipt shown · $0 to reverify";
  findings();
  source();
  $("cards").scrollTop = 0;
}
async function load(verify = false) {
  const id = $("sample").value,
    n = ++seq;
  if (!id) return;
  try {
    const d = await api("/api/samples/" + id + (verify ? "/reverify" : ""), {
      method: verify ? "POST" : "GET",
    });
    if (n === seq) {
      show(d);
      if (verify)
        $("status").textContent =
          "Reverified locally · " + d.cards.length + " checks · $0 spent";
    }
  } catch (e) {
    $("status").textContent = e.message;
  }
}
$("sample").onchange = () => load();
$("verify").onclick = () => load(true);
$("prev").onclick = () => {
  page--;
  source();
};
$("next").onclick = () => {
  page++;
  source();
};
$("zoom").onclick = () => {
  zoom = !zoom;
  source();
};
$("tabs").onclick = (e) => {
  if (e.target.dataset.id) {
    tab = e.target.dataset.id;
    source();
  }
};
for (const format of ["md", "json"])
  $(format).onclick = () => {
    if (!data) return;
    const a = el("a");
    a.download = "errata-" + data.name + "." + format;
    if (data.name !== "live")
      a.href = "/api/samples/" + data.name + "/export?format=" + format;
    else {
      const { pages, ...report } = data;
      const content =
        format === "json"
          ? JSON.stringify(report, null, 2)
          : "# Errata audit\n\n~~~json\n" +
            JSON.stringify(report, null, 2).replaceAll("~", "\\u007e") +
            "\n~~~";
      a.href = URL.createObjectURL(new Blob([content], { type: "text/plain" }));
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    }
    a.click();
  };
$("benchmark").onclick = () => $("evidence").showModal();
$("dismiss").onclick = () => $("evidence").close();
$("live").onclick = () => $("drawer").showModal();
$("close").onclick = () => $("drawer").close();
$("drawer").onclose = () => {
  $("upload").reset();
  $("secret").value = "";
  $("secret").hidden = true;
  $("secret").required = false;
  $("error").textContent = "";
};
$("own").onchange = () => {
  $("secret").hidden = !$("own").checked;
  $("secret").required = $("own").checked;
  $("secret").value = "";
};
$("upload").onsubmit = async (e) => {
  e.preventDefault();
  const headers = {};
  if ($("own").checked) headers["X-Nebius-Api-Key"] = $("secret").value;
  $("secret").value = "";
  $("submit").disabled = true;
  $("error").textContent = "Running direct audit…";
  try {
    const d = await api("/api/audit/live", {
      method: "POST",
      body: new FormData(e.target),
      headers,
    });
    ++seq;
    show(d);
    $("drawer").close();
  } catch (err) {
    $("error").textContent = err.message;
  } finally {
    $("submit").disabled = false;
  }
};
async function init() {
  const s = $("sample");
  s.add(new Option("Choose a bundle", ""));
  s.options[0].disabled = true;
  for (const id of await api("/api/samples")) s.add(new Option(names[id], id));
  s.value = "figure_mismatch_bug";
  await load();
}
init().catch(() => {
  $("status").textContent = "Could not load sample bundles.";
});
