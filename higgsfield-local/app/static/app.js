/* Soul Local frontend — no build step, no dependencies. */

const state = {
  presets: [],
  preset: "none",
  aspectRatio: "1:1",
  quality: "standard",
  batch: 2,
  enhance: true,
  referenceDataUrl: null,
  polling: null,
};

const $ = (id) => document.getElementById(id);

/* ---------- bootstrap ---------- */

async function init() {
  const [info, presets, history] = await Promise.all([
    fetch("/api/info").then((r) => r.json()),
    fetch("/api/presets").then((r) => r.json()),
    fetch("/api/history").then((r) => r.json()),
  ]);

  $("backend-pill").textContent = `engine: ${info.backend_description}`;
  state.presets = presets;

  renderChips("aspect-row", info.aspect_ratios, state.aspectRatio, (v) => {
    state.aspectRatio = v;
  });
  renderChips("quality-row", info.qualities, state.quality, (v) => {
    state.quality = v;
  });
  renderPresets();
  renderHistory(history);
}

function renderChips(containerId, values, active, onPick) {
  const row = $(containerId);
  row.innerHTML = "";
  values.forEach((value) => {
    const chip = document.createElement("button");
    chip.className = "chip" + (value === active ? " active" : "");
    chip.textContent = value;
    chip.onclick = () => {
      onPick(value);
      row.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
    };
    row.appendChild(chip);
  });
}

function renderPresets() {
  const strip = $("preset-strip");
  strip.innerHTML = "";
  state.presets.forEach((preset) => {
    const card = document.createElement("div");
    card.className = "preset-card" + (preset.id === state.preset ? " active" : "");
    card.style.background = `linear-gradient(135deg, ${preset.colors[0]}, ${preset.colors[1]})`;
    card.title = preset.description;
    card.innerHTML = `<span class="preset-name">${preset.name}</span>`;
    card.onclick = () => {
      state.preset = preset.id;
      $("selected-preset-label").textContent = preset.name;
      strip.querySelectorAll(".preset-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
    };
    strip.appendChild(card);
  });
}

/* ---------- generation ---------- */

async function generate() {
  const prompt = $("prompt").value.trim();
  if (!prompt) {
    $("prompt").focus();
    return;
  }

  const seedRaw = $("seed").value.trim();
  const body = {
    prompt,
    preset: state.preset,
    aspect_ratio: state.aspectRatio,
    quality: state.quality,
    batch: Number($("batch").value),
    enhance: $("enhance").checked,
    seed: seedRaw === "" ? null : Number(seedRaw),
    reference_image: state.referenceDataUrl,
    strength: Number($("strength").value),
  };

  setGenerating(true);
  showSkeletons(body.batch);

  try {
    const resp = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!resp.ok) {
      const detail = (await resp.json().catch(() => ({}))).detail;
      throw new Error(detail || `server error ${resp.status}`);
    }
    const { job_id } = await resp.json();
    pollJob(job_id);
  } catch (err) {
    showError(err.message);
    setGenerating(false);
  }
}

function pollJob(jobId) {
  clearInterval(state.polling);
  state.polling = setInterval(async () => {
    let job;
    try {
      job = await fetch(`/api/jobs/${jobId}`).then((r) => r.json());
    } catch {
      return; // transient network error; keep polling
    }

    if (job.status === "running" || job.status === "queued") {
      $("job-status").textContent =
        job.status === "queued"
          ? "queued…"
          : `generating… ${Math.round((job.progress || 0) * 100)}%`;
      renderResults(job.images, true, Math.max(0, expectedCount() - job.images.length));
      return;
    }

    clearInterval(state.polling);
    setGenerating(false);

    if (job.status === "error") {
      showError(job.error || "generation failed");
      return;
    }
    $("job-status").textContent = "";
    renderResults(job.images, false, 0, job.entry);
    prependHistory(job.entry);
  }, 900);
}

function expectedCount() {
  return Number($("batch").value);
}

function setGenerating(on) {
  const btn = $("generate");
  btn.disabled = on;
  btn.textContent = on ? "Generating…" : "Generate";
  if (!on) $("job-status").textContent = "";
}

/* ---------- rendering ---------- */

function showSkeletons(count) {
  const grid = $("results");
  grid.innerHTML = "";
  for (let i = 0; i < count; i++) {
    const sk = document.createElement("div");
    sk.className = "result-card skeleton";
    grid.appendChild(sk);
  }
}

function renderResults(images, stillRunning, remainingSkeletons, entry) {
  const grid = $("results");
  grid.innerHTML = "";
  (images || []).forEach((img) => {
    const card = document.createElement("div");
    card.className = "result-card";
    card.innerHTML = `
      <img src="${img.url}" alt="generated image">
      <div class="result-meta"><span>seed ${img.seed}</span><a href="${img.url}" download onclick="event.stopPropagation()" style="color:inherit">download</a></div>`;
    card.onclick = () => openLightbox(img.url, entry ? entry.full_prompt : "");
    grid.appendChild(card);
  });
  for (let i = 0; i < remainingSkeletons; i++) {
    const sk = document.createElement("div");
    sk.className = "result-card skeleton";
    grid.appendChild(sk);
  }
}

function showError(message) {
  const grid = $("results");
  grid.innerHTML = `<div class="error-note">⚠ ${message}</div>`;
}

function renderHistory(entries) {
  const list = $("history");
  list.innerHTML = "";
  if (!entries.length) {
    list.innerHTML = '<div class="empty-note">Nothing yet — your generations will appear here.</div>';
    return;
  }
  entries.forEach((entry) => list.appendChild(historyItem(entry)));
}

function prependHistory(entry) {
  const list = $("history");
  const empty = list.querySelector(".empty-note");
  if (empty) empty.remove();
  list.prepend(historyItem(entry));
}

function historyItem(entry) {
  const item = document.createElement("div");
  item.className = "history-item";

  const thumbs = document.createElement("div");
  thumbs.className = "history-thumbs";
  entry.images.slice(0, 4).forEach((img) => {
    const el = document.createElement("img");
    el.src = img.url;
    el.onclick = () => openLightbox(img.url, entry.full_prompt);
    thumbs.appendChild(el);
  });

  const info = document.createElement("div");
  info.className = "history-info";
  const when = new Date(entry.created_at * 1000).toLocaleString();
  info.innerHTML = `
    <div class="history-prompt">${escapeHtml(entry.prompt)}</div>
    <div class="history-meta">${entry.preset_name} · ${entry.aspect_ratio} · ${entry.quality} · seed ${entry.seed} · ${when}</div>`;

  const reuse = document.createElement("button");
  reuse.className = "history-reuse";
  reuse.textContent = "Reuse";
  reuse.onclick = () => {
    $("prompt").value = entry.prompt;
    $("seed").value = entry.seed;
    const preset = state.presets.find((p) => p.id === entry.preset);
    if (preset) {
      state.preset = preset.id;
      $("selected-preset-label").textContent = preset.name;
      renderPresets();
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  item.append(thumbs, info, reuse);
  return item;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

/* ---------- lightbox ---------- */

function openLightbox(url, caption) {
  $("lightbox-img").src = url;
  $("lightbox-meta").textContent = caption || "";
  $("lightbox").hidden = false;
}
$("lightbox").onclick = () => ($("lightbox").hidden = true);

/* ---------- reference image ---------- */

const refDrop = $("ref-drop");
const refInput = $("ref-input");

refDrop.onclick = (e) => {
  if (e.target.id !== "ref-clear") refInput.click();
};
refInput.onchange = () => refInput.files[0] && loadReference(refInput.files[0]);

refDrop.ondragover = (e) => {
  e.preventDefault();
  refDrop.classList.add("dragover");
};
refDrop.ondragleave = () => refDrop.classList.remove("dragover");
refDrop.ondrop = (e) => {
  e.preventDefault();
  refDrop.classList.remove("dragover");
  if (e.dataTransfer.files[0]) loadReference(e.dataTransfer.files[0]);
};

function loadReference(file) {
  const reader = new FileReader();
  reader.onload = () => {
    state.referenceDataUrl = reader.result;
    $("ref-preview").src = reader.result;
    $("ref-preview").hidden = false;
    $("ref-drop-text").hidden = true;
    $("ref-clear").hidden = false;
    $("strength-wrap").hidden = false;
  };
  reader.readAsDataURL(file);
}

$("ref-clear").onclick = (e) => {
  e.stopPropagation();
  state.referenceDataUrl = null;
  refInput.value = "";
  $("ref-preview").hidden = true;
  $("ref-drop-text").hidden = false;
  $("ref-clear").hidden = true;
  $("strength-wrap").hidden = true;
};

/* ---------- small bindings ---------- */

$("batch").oninput = () => ($("batch-value").textContent = $("batch").value);
$("strength").oninput = () => ($("strength-value").textContent = $("strength").value);
$("generate").onclick = generate;
$("prompt").addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") generate();
});

init();
