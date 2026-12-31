(() => {
  // Mobile nav toggle
  const toggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector(".site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Photo lightbox
  const lb = document.getElementById("lightbox");
  const triggers = Array.from(document.querySelectorAll(".lightbox-trigger"));
  if (!lb || !triggers.length) return;

  const imgEl = lb.querySelector(".lightbox__img");
  const capEl = lb.querySelector(".lightbox__caption");
  let idx = 0;

  const show = (i) => {
    idx = (i + triggers.length) % triggers.length;
    const t = triggers[idx];
    imgEl.src = t.src;
    imgEl.alt = t.alt || "";
    capEl.textContent = t.alt ? `${t.alt} (${idx + 1} / ${triggers.length})` : `${idx + 1} / ${triggers.length}`;
    lb.classList.add("is-open");
    lb.setAttribute("aria-hidden", "false");
  };

  const close = () => {
    lb.classList.remove("is-open");
    lb.setAttribute("aria-hidden", "true");
  };

  triggers.forEach((t, i) => t.addEventListener("click", () => show(i)));
  lb.querySelector(".lightbox__close").addEventListener("click", close);
  lb.querySelector(".lightbox__prev").addEventListener("click", () => show(idx - 1));
  lb.querySelector(".lightbox__next").addEventListener("click", () => show(idx + 1));
  lb.addEventListener("click", (e) => {
    if (e.target === lb) close();
  });
  document.addEventListener("keydown", (e) => {
    if (!lb.classList.contains("is-open")) return;
    if (e.key === "Escape") close();
    if (e.key === "ArrowLeft") show(idx - 1);
    if (e.key === "ArrowRight") show(idx + 1);
  });
})();
