() => {
  // One consistent light design, whatever the operating system theme is.
  document.body.classList.remove("dark");
  document.documentElement.classList.remove("dark");

  // On phones the sidebar is a drawer, so start with it closed.
  const closeOnPhone = () => {
    const toggle = document.querySelector("#senora-sidebar .toggle-button");
    if (!toggle) return setTimeout(closeOnPhone, 100);
    if (window.innerWidth <= 768 && toggle.parentElement.classList.contains("open")) {
      toggle.click();
    }
  };
  closeOnPhone();

  // Ripple on buttons, and close the drawer after a choice on phones.
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
  document.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;

    if (!calm.matches && button.matches(".senora-primary, .senora-card")) {
      const box = button.getBoundingClientRect();
      const ripple = document.createElement("span");
      ripple.className = "senora-ripple";
      ripple.style.left = `${event.clientX - box.left}px`;
      ripple.style.top = `${event.clientY - box.top}px`;
      button.appendChild(ripple);
      setTimeout(() => ripple.remove(), 600);
    }

    if (window.innerWidth <= 768 && button.matches(".senora-category, .senora-primary")) {
      const sidebar = button.closest("#senora-sidebar");
      const toggle = sidebar && sidebar.querySelector(".toggle-button");
      if (toggle) setTimeout(() => toggle.click(), 150);
    }
  }, true);
}
