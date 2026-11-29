/* Study page: a focus / break timer. Finished focus sessions are saved for logged-in students. */
(function () {
  const root = document.getElementById("timer");
  if (!root) return;

  const loggedIn = root.dataset.loggedIn === "1";
  const timeEl = document.getElementById("time");
  const labelEl = document.getElementById("mode-label");
  const ring = document.getElementById("ring");
  const startBtn = document.getElementById("t-start");
  const resetBtn = document.getElementById("t-reset");
  const msg = document.getElementById("t-msg");
  const baseTitle = document.title;

  let mode = { name: "Focus", minutes: 25, focus: true };
  let remaining = mode.minutes * 60;
  let endAt = 0;
  let timer = null;

  const fmt = (s) => String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0");

  function draw() {
    const total = mode.minutes * 60;
    timeEl.textContent = fmt(remaining);
    labelEl.textContent = mode.name;
    ring.style.setProperty("--p", (((total - remaining) / total) * 100).toFixed(1));
    document.title = timer ? `${fmt(remaining)} ${mode.name} | StudyBuddy` : baseTitle;
  }

  function say(text) { msg.textContent = text; }

  function beep() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.frequency.value = 880;
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.8);
      osc.start();
      osc.stop(ctx.currentTime + 0.8);
    } catch (e) { /* sound is optional */ }
  }

  function stop() {
    clearInterval(timer);
    timer = null;
  }

  function tick() {
    remaining = Math.max(0, Math.ceil((endAt - Date.now()) / 1000));
    draw();
    if (remaining === 0) done();
  }

  function start() {
    if (timer) { stop(); startBtn.textContent = "Resume"; draw(); return; }
    endAt = Date.now() + remaining * 1000;
    timer = setInterval(tick, 250);
    startBtn.textContent = "Pause";
    tick();
  }

  function reset() {
    stop();
    remaining = mode.minutes * 60;
    startBtn.textContent = "Start";
    draw();
  }

  function done() {
    stop();
    beep();
    const minutes = mode.minutes;
    reset();
    if (!mode.focus) { say("Break finished. Ready for the next session?"); return; }
    if (!loggedIn) { say("Session finished. Log in to save your study time."); return; }
    fetch("/api/study/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ minutes }),
    })
      .then((r) => r.json().then((j) => ({ ok: r.ok, j })))
      .then(({ ok, j }) => {
        if (!ok) { say(j.error || "Could not save your session."); return; }
        say(`Saved ${minutes} minutes. Nice work!`);
        setTimeout(() => { if (!timer) location.reload(); }, 1800);
      })
      .catch(() => say("Could not save your session."));
  }

  root.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      root.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      mode = { name: btn.dataset.name, minutes: Number(btn.dataset.minutes), focus: !!btn.dataset.focus };
      reset();
    });
  });
  startBtn.addEventListener("click", start);
  resetBtn.addEventListener("click", reset);
  draw();
})();
