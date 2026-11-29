/* Note page: tabs, summary, flip flashcards and the quiz. */
(function () {
  const data = JSON.parse(document.getElementById("note-data").textContent);
  const tabs = document.querySelectorAll(".tab");
  const panels = {
    summary: document.getElementById("panel-summary"),
    flashcards: document.getElementById("panel-flashcards"),
    quiz: document.getElementById("panel-quiz"),
    slides: document.getElementById("panel-slides"),
  };
  const loaded = {};

  function show(kind) {
    tabs.forEach((t) => {
      const on = t.dataset.tab === kind;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on);
    });
    Object.keys(panels).forEach((k) => { panels[k].hidden = k !== kind; });
    if (!loaded[kind]) load(kind);
  }

  async function load(kind) {
    const body = panels[kind].querySelector(".panel-body");
    if (data[kind]) { render(kind, data[kind], body); loaded[kind] = true; return; }

    body.innerHTML = '<div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div>';
    try {
      const res = await fetch(`/api/note/${data.token}/${kind}`, { method: "POST" });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Something went wrong.");
      data[kind] = json.result;
      render(kind, json.result, body);
      loaded[kind] = true;
    } catch (err) {
      body.innerHTML = "";
      const msg = el("p", "err");
      msg.textContent = err.message;
      const retry = el("button", "btn");
      retry.type = "button";
      retry.textContent = "Try again";
      retry.addEventListener("click", () => load(kind));
      body.append(msg, retry);
    }
  }

  function render(kind, result, body) {
    if (kind === "summary") body.innerHTML = renderText(result);
    else if (kind === "flashcards") renderCards(result, body);
    else if (kind === "slides") renderSlides(result, body);
    else renderQuiz(result, body);
    panels[kind].querySelector(".tools").hidden = false; // show the download button
  }

  function renderSlides(slides, body) {
    body.innerHTML = "";
    const hint = el("p", "hint");
    hint.textContent = "Preview of your slides. Download the PowerPoint file to edit them.";
    const grid = el("div", "slides");

    const first = el("div", "slide");
    const t = el("h3");
    t.textContent = data.title;
    const sub = el("p", "sub");
    sub.textContent = "Study slides made with StudyBuddy AI";
    first.append(t, sub);
    grid.append(first);

    slides.forEach((s, i) => {
      const card = el("div", "slide");
      const h = el("h3");
      h.textContent = s.title;
      const ul = el("ul");
      s.bullets.forEach((b) => { const li = el("li"); li.textContent = b; ul.append(li); });
      const n = el("span", "slide-n");
      n.textContent = i + 2;
      card.append(h, ul, n);
      grid.append(card);
    });
    body.append(hint, grid);
  }

  function renderCards(cards, body) {
    body.innerHTML = "";
    const hint = el("p", "hint");
    hint.textContent = "Tap a card to see the answer.";
    const grid = el("div", "cards");
    cards.forEach((c) => {
      const card = el("button", "flip");
      card.type = "button";
      card.innerHTML = '<span class="inner"><span class="face front"></span><span class="face back"></span></span>';
      card.querySelector(".front").textContent = c.question;
      card.querySelector(".back").textContent = c.answer;
      card.addEventListener("click", () => card.classList.toggle("flipped"));
      grid.append(card);
    });
    body.append(hint, grid);
  }

  function renderQuiz(quiz, body) {
    body.innerHTML = "";
    let answered = 0;
    let score = 0;
    const result = el("div", "quiz-result");
    result.hidden = true;

    quiz.forEach((q, qi) => {
      const box = el("div", "q");
      const title = el("h3");
      title.textContent = `${qi + 1}. ${q.question}`;
      box.append(title);
      const explain = el("p", "explain");
      explain.hidden = true;
      explain.textContent = q.explanation;

      q.options.forEach((option, oi) => {
        const btn = el("button", "opt");
        btn.type = "button";
        btn.textContent = option;
        btn.addEventListener("click", () => {
          if (box.dataset.done) return;
          box.dataset.done = "1";
          const right = oi === q.answer;
          btn.classList.add(right ? "right" : "wrong");
          if (!right) box.querySelectorAll(".opt")[q.answer].classList.add("right");
          if (right) score++;
          explain.hidden = !q.explanation;
          answered++;
          if (answered === quiz.length) {
            result.innerHTML = "";
            const text = el("strong");
            text.textContent = `You scored ${score} out of ${quiz.length}.`;
            const again = el("button", "btn");
            again.type = "button";
            again.textContent = "Try again";
            again.addEventListener("click", () => renderQuiz(quiz, body));
            result.append(text, again);
            if (data.loggedIn) {
              fetch(`/api/note/${data.token}/quiz/attempt`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ score, total: quiz.length }),
              }).then((r) => {
                if (r.ok) {
                  const saved = el("span", "saved");
                  saved.textContent = "Saved to your progress.";
                  result.insertBefore(saved, again);
                }
              }).catch(() => {});
            }
            result.hidden = false;
            result.scrollIntoView({ behavior: "smooth", block: "nearest" });
          }
        });
        box.append(btn);
      });
      box.append(explain);
      body.append(box);
    });
    body.append(result);
  }

  tabs.forEach((t) => t.addEventListener("click", () => show(t.dataset.tab)));
  show("summary");
})();
