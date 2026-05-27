/* ============================================================
   FakeDetector – Frontend Script  (Backend-connected version)
   API base: http://localhost:5000/api
   ============================================================ */

const API = "http://localhost:5000/api";

// ── THEME ──────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  const saved = localStorage.getItem("theme");
  const btn   = document.getElementById("darkModeToggle");
  if (saved === "dark") {
    document.body.classList.add("dark-mode");
    if (btn) btn.innerHTML = '<i class="bi bi-sun"></i> Light Mode';
  } else {
    if (btn) btn.innerHTML = '<i class="bi bi-moon"></i> Dark Mode';
  }

  // Auto-load page data
  const p = window.location.pathname;
  if (p.includes("history"))  loadHistory();
  if (p.includes("news"))     loadNews();
  if (p.includes("results"))  loadResultsPage();
  if (p.includes("home"))     loadStats();
});

const darkModeToggle = document.getElementById("darkModeToggle");
if (darkModeToggle) {
  darkModeToggle.addEventListener("click", () => {
    document.body.classList.toggle("dark-mode");
    const dark = document.body.classList.contains("dark-mode");
    localStorage.setItem("theme", dark ? "dark" : "light");
    darkModeToggle.innerHTML = dark
      ? '<i class="bi bi-sun"></i> Light Mode'
      : '<i class="bi bi-moon"></i> Dark Mode';
  });
}

// ── LIVE STATS ON HOME PAGE ────────────────────────────────
async function loadStats() {
  try {
    const res  = await fetch(`${API}/stats`);
    const data = await res.json();
    const total   = document.getElementById("statTotal");
    const fake    = document.getElementById("statFake");
    const trusted = document.getElementById("statTrusted");
    if (total)   total.textContent   = (data.total_analyses  || 0).toLocaleString() + "+";
    if (fake)    fake.textContent    = (data.fake_detected   || 0).toLocaleString();
    if (trusted) trusted.textContent = (data.avg_confidence  || 98) + "%";
  } catch { /* keep static values */ }
}

// ── DETECT ─────────────────────────────────────────────────
async function detect() {
  const textEl = document.getElementById("inputText");
  const text   = textEl?.value?.trim();
  if (!text) { alert("Paste some content first!"); return; }

  const btn = document.querySelector(".btn-analyze");
  if (btn) { btn.disabled = true; btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Analysing…'; }

  try {
    const res  = await fetch(`${API}/detect`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ text }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Server error");

    // Persist for results page
    localStorage.setItem("lastResult", JSON.stringify({ ...data, text: text.substring(0, 200) }));

    // Render inline result
    const box     = document.getElementById("resultBox");
    const title   = document.getElementById("resultTitle");
    const explain = document.getElementById("resultExplain");
    const fill    = document.getElementById("meterFill");
    const conf    = document.getElementById("confidence");

    if (box) {
      box.style.display = "block";
      box.className = data.result === "FAKE" ? "result fake" : "result real";
      if (title)   title.innerHTML   = data.result === "FAKE" ? "❌ FAKE NEWS" : "✅ REAL NEWS";
      if (explain) explain.innerHTML = data.explanation;
      if (conf)    conf.innerHTML    = `Confidence: ${data.confidence}%`;
      if (fill) {
        fill.style.width      = data.confidence + "%";
        fill.style.background = data.result === "FAKE" ? "#ef4444" : "#10b981";
      }

      // Flags list
      if (data.flags?.length) {
        let flagEl = document.getElementById("flagList");
        if (!flagEl) {
          flagEl    = document.createElement("ul");
          flagEl.id = "flagList";
          flagEl.style.cssText = "margin-top:10px;font-size:0.85rem;opacity:0.85;padding-left:1.2rem;";
          explain?.after(flagEl);
        }
        flagEl.innerHTML = data.flags.map(f => `<li>${f}</li>`).join("");
      }

      // Scroll to result
      box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

  } catch (err) {
    alert("Analysis failed: " + err.message + "\n\nMake sure the Flask backend is running on port 5000.");
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="bi bi-search"></i> Analyze'; }
  }
}

// ── DOWNLOAD REPORT ────────────────────────────────────────
function downloadReport() {
  const raw  = localStorage.getItem("lastResult");
  const data = raw ? JSON.parse(raw) : null;
  const result      = data?.result      || "UNKNOWN";
  const confidence  = data?.confidence  || "N/A";
  const explanation = data?.explanation || "No details available.";
  const flags       = data?.flags?.join("\n  - ") || "None";
  const content     = data?.text        || "N/A";
  const timestamp   = new Date().toLocaleString();

  const report = `
==============================
 FAKE DETECTOR AI — REPORT
==============================
Date        : ${timestamp}
Result      : ${result}
Confidence  : ${confidence}%

Analysed Content:
  ${content}

Verdict:
  ${explanation}

Flags Detected:
  - ${flags}

==============================
  Powered by FakeDetector AI
==============================`.trim();

  const blob = new Blob([report], { type: "text/plain" });
  const link = document.createElement("a");
  link.href     = URL.createObjectURL(blob);
  link.download = `FakeDetector_Report_${Date.now()}.txt`;
  link.click();
}

// ── RESULTS PAGE ───────────────────────────────────────────
function loadResultsPage() {
  const raw  = localStorage.getItem("lastResult");
  if (!raw) return;
  const data = JSON.parse(raw);

  const statusEl = document.querySelector(".status");
  const barEl    = document.querySelector(".progress-bar");

  if (statusEl) {
    const h4 = statusEl.querySelector("h4");
    const p  = statusEl.querySelector("p");
    statusEl.className = `status ${data.result === "FAKE" ? "fake" : "real"} mb-4`;
    if (h4) h4.innerHTML = data.result === "FAKE" ? "❌ Fake News Detected" : "✅ Real News Verified";
    if (p)  p.textContent = data.explanation;
  }

  if (barEl) {
    barEl.style.width = data.confidence + "%";
    barEl.textContent = data.confidence + "%";
    barEl.className   = `progress-bar ${data.result === "FAKE" ? "bg-danger" : "bg-success"}`;
  }

  // Populate dynamic flags section
  const flagsSection = document.getElementById("dynamicFlags");
  if (flagsSection && data.flags?.length) {
    flagsSection.innerHTML = data.flags.map(f => `
      <div class="col-md-4">
        <div class="feature">
          <h6><i class="bi bi-flag-fill text-warning"></i> Detected Flag</h6>
          <p>${f}</p>
        </div>
      </div>`).join("");
  }
}

// ── HISTORY ────────────────────────────────────────────────
async function loadHistory(search = "") {
  const tbody = document.getElementById("historyTable");
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4">
    <span class="spinner-border spinner-border-sm me-2"></span>Loading from database…
  </td></tr>`;

  try {
    const url  = `${API}/history?limit=50${search ? "&search=" + encodeURIComponent(search) : ""}`;
    const res  = await fetch(url);
    const data = await res.json();

    if (!data.items?.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-muted">No history found.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.items.map((r, i) => `
      <tr>
        <td>${i + 1}</td>
        <td title="${escHtml(r.content)}">${escHtml(r.content.substring(0, 70))}${r.content.length > 70 ? "…" : ""}</td>
        <td><span class="badge-${r.result === 'FAKE' ? 'fake' : 'real'}">${r.result}</span></td>
        <td>${r.confidence}%</td>
        <td>${r.created_at}</td>
      </tr>`).join("");

    // Update record count
    const countEl = document.getElementById("recordCount");
    if (countEl) countEl.textContent = `${data.total} record${data.total !== 1 ? "s" : ""}`;

  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-danger">
      ⚠️ Could not load history. Make sure the Flask backend is running.<br>
      <small>${err.message}</small>
    </td></tr>`;
  }
}

// Live search
const searchInput = document.getElementById("searchInput");
if (searchInput) {
  let debounce;
  searchInput.addEventListener("keyup", function () {
    clearTimeout(debounce);
    debounce = setTimeout(() => loadHistory(this.value.trim()), 300);
  });
}

async function clearHistory() {
  if (!confirm("Are you sure you want to clear all history records?")) return;
  try {
    await fetch(`${API}/history/clear`, { method: "DELETE" });
    loadHistory();
  } catch { alert("Failed to clear history."); }
}

// ── NEWS ───────────────────────────────────────────────────
async function loadNews(label = "") {
  const grid = document.getElementById("newsGrid");
  if (!grid) return;
  grid.innerHTML = `<div class="col-12 text-center py-5">
    <span class="spinner-border spinner-border-sm me-2"></span>Loading news from database…
  </div>`;

  try {
    const url  = label ? `${API}/news?label=${label}` : `${API}/news`;
    const res  = await fetch(url);
    const news = await res.json();

    if (!news.length) {
      grid.innerHTML = `<div class="col-12 text-center text-muted py-5">No articles found.</div>`;
      return;
    }

    grid.innerHTML = news.map(n => `
      <div class="col-md-4">
        <div class="news-card" onclick="openModal(${JSON.stringify(n.title)},${JSON.stringify(n.label)},${JSON.stringify(n.image_url)},${JSON.stringify(n.summary || '')})">
          <img src="${escHtml(n.image_url)}" alt="${escHtml(n.title)}" onerror="this.src='https://via.placeholder.com/400x220?text=No+Image'">
          <div class="news-content">
            <span class="badge badge-${n.label === 'FAKE' ? 'fake' : 'real'}">${n.label}</span>
            <h5>${escHtml(n.title)}</h5>
            <p>${escHtml((n.summary || "").substring(0, 100))}…</p>
          </div>
        </div>
      </div>`).join("");
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger text-center py-5">
      ⚠️ Could not connect to backend.<br><small>${err.message}</small>
    </div>`;
  }
}

function filterNews(label) {
  // Highlight active button
  document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active-filter"));
  event?.target?.classList.add("active-filter");
  loadNews(label);
}

// ── NEWS MODAL ─────────────────────────────────────────────
function openModal(title, label, imgSrc, description) {
  const labelEl = document.getElementById("newsModalLabel");
  const badge   = document.getElementById("modalBadge");
  const img     = document.getElementById("modalImage");
  const desc    = document.getElementById("modalDescription");
  if (labelEl) labelEl.textContent  = title;
  if (badge)   { badge.textContent  = label; badge.className = `badge badge-${label === "FAKE" ? "fake" : "real"}`; }
  if (img)     img.src              = imgSrc;
  if (desc)    desc.textContent     = description;
  new bootstrap.Modal(document.getElementById("newsModal")).show();
}

// ── FEEDBACK FORM ──────────────────────────────────────────
const contactForm = document.getElementById("contactForm");
if (contactForm) {
  contactForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    const nameEl    = this.querySelector('input[type="text"]');
    const emailEl   = this.querySelector('input[type="email"]');
    const msgEl     = this.querySelector("textarea");
    const submitBtn = this.querySelector('button[type="submit"]');

    const name    = nameEl?.value.trim();
    const email   = emailEl?.value.trim();
    const message = msgEl?.value.trim();

    if (!name || !email || !message) { alert("Please fill in all fields."); return; }

    if (submitBtn) { submitBtn.disabled = true; submitBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Sending…'; }

    try {
      const res  = await fetch(`${API}/feedback`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ name, email, message }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error);
      alert("✅ " + data.message);
      this.reset();
    } catch (err) {
      alert("❌ Could not send message: " + err.message);
    } finally {
      if (submitBtn) { submitBtn.disabled = false; submitBtn.innerHTML = '<i class="bi bi-envelope"></i> Send Message'; }
    }
  });
}

// ── HELPERS ────────────────────────────────────────────────
function escHtml(s) {
  return String(s ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function logout() {
  alert("You have been logged out successfully!");
  window.location.href = "index.html";
}
