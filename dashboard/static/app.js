// app.js — Helper dashboard PTC Auto Claim Assistant.

async function apiPost(path, data) {
  const msg = document.getElementById("api-msg");
  try {
    const resp = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: data ? JSON.stringify(data) : "{}",
    });
    const hasil = await resp.json();
    if (msg) msg.textContent = hasil.pesan || hasil.error || JSON.stringify(hasil);
    if (hasil.ok) setTimeout(() => location.reload(), 800);
  } catch (e) {
    if (msg) msg.textContent = "Error: " + e;
  }
}

async function klaimManual(taskId) {
  const tx = prompt("Transaction ID dari situs (kosong bila tidak ada):") || null;
  await apiPost("/api/claim", { task_id: taskId, transaction_id: tx });
}

async function captchaSelesai(taskId) {
  if (!confirm("Pastikan CAPTCHA sudah diselesaikan secara manual di situs. Lanjutkan?")) return;
  await apiPost("/api/captcha-done", { task_id: taskId });
}

// Polling timer di halaman dashboard.
async function perbaruiTimer() {
  const el = document.getElementById("timer");
  if (!el) return;
  try {
    const resp = await fetch("/api/timer");
    const t = await resp.json();
    el.textContent = t.berjalan
      ? `Tugas #${t.task_id} — sisa ${t.sisa_detik} detik${t.dijeda ? " (dijeda)" : ""}`
      : "tidak ada timer aktif";
  } catch (e) { /* abaikan */ }
}
setInterval(perbaruiTimer, 2000);
perbaruiTimer();

// Upload CSV di halaman Rewards.
const csvForm = document.getElementById("csv-form");
if (csvForm) {
  csvForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = document.getElementById("api-msg");
    const resp = await fetch("/api/import-csv", { method: "POST", body: new FormData(csvForm) });
    const hasil = await resp.json();
    if (msg) msg.textContent = `Diimpor: ${hasil.diimpor} pembayaran. Error: ${hasil.error ? hasil.error.join("; ") : "tidak ada"}`;
    if (hasil.ok) setTimeout(() => location.reload(), 1000);
  });
}
