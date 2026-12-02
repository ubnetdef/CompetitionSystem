(() => {
  const openPanels = new WeakMap();

  document.addEventListener("click", (event) => {
    const opener = event.target.closest("[data-panel-open]");
    if (opener) {
      const panelId = opener.dataset.panelOpen;
      const panel = document.getElementById(panelId);
      if (!(panel instanceof HTMLDialogElement)) {
        throw new Error(`Action panel "${panelId}" was not found.`);
      }

      openPanels.set(panel, opener);
      if (!panel.open) panel.showModal();
      panel.scrollTop = 0;
      panel.querySelector(".action-panel-content")?.scrollTo(0, 0);
      window.scrollTo(0, 0);
      const firstField =
        panel.querySelector("[autofocus]") ||
        panel.querySelector(
          "input:not([type='hidden']):not([disabled]), select:not([disabled]), textarea:not([disabled])",
        );
      firstField?.focus();
      return;
    }

    const closeButton = event.target.closest("[data-panel-close]");
    if (closeButton) {
      closeButton.closest("dialog.action-panel").close();
    }
  });

  document.querySelectorAll("dialog.action-panel").forEach((panel) => {
    panel.addEventListener("click", (event) => {
      if (event.target === panel) {
        panel.close();
      }
    });
    panel.addEventListener("close", () => {
      openPanels.get(panel)?.focus();
    });
    if (panel.hasAttribute("data-panel-auto-open")) {
      panel.showModal();
      panel.scrollTop = 0;
      panel.querySelector(".action-panel-content")?.scrollTo(0, 0);
      window.scrollTo(0, 0);
      panel.querySelector("[autofocus]")?.focus();
    }
  });
})();
