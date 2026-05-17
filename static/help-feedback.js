document.addEventListener("DOMContentLoaded", () => {
  const helpBtn = document.getElementById("help-btn");
  const feedbackBtn = document.getElementById("feedback-btn");
  const helpDialog = document.getElementById("help-dialog");
  const helpContent = document.getElementById("help-content");
  const helpClose = document.getElementById("help-close");
  const feedbackDialog = document.getElementById("feedback-dialog");
  const feedbackForm = document.getElementById("feedback-form");
  const feedbackName = document.getElementById("feedback-name");
  const feedbackMessage = document.getElementById("feedback-message");
  const feedbackStatus = document.getElementById("feedback-status");
  const feedbackCancel = document.getElementById("feedback-cancel");

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  async function loadHelp() {
    const res = await fetch("/api/help");
    if (!res.ok) throw new Error("Hilfe konnte nicht geladen werden.");
    const data = await res.json();
    helpContent.innerHTML = (data.sections || [])
      .map(
        (section) => `
        <section class="help-section">
          <h3>${escapeHtml(section.title)}</h3>
          <p>${escapeHtml(section.content)}</p>
        </section>`,
      )
      .join("");
  }

  if (helpBtn && helpDialog) {
    helpBtn.addEventListener("click", async () => {
      try {
        await loadHelp();
        helpDialog.showModal();
      } catch (err) {
        if (window.AppDialogs) {
          window.AppDialogs.showMessage("Hinweis", err.message);
        } else {
          alert(err.message);
        }
      }
    });
  }

  if (helpClose && helpDialog) {
    helpClose.addEventListener("click", () => helpDialog.close());
    helpDialog.addEventListener("cancel", (e) => {
      e.preventDefault();
      helpDialog.close();
    });
  }

  if (feedbackBtn && feedbackDialog) {
    feedbackBtn.addEventListener("click", () => {
      feedbackStatus.hidden = true;
      feedbackStatus.textContent = "";
      feedbackForm.reset();
      feedbackDialog.showModal();
      feedbackMessage.focus();
    });
  }

  if (feedbackCancel && feedbackDialog) {
    feedbackCancel.addEventListener("click", () => feedbackDialog.close());
    feedbackDialog.addEventListener("cancel", (e) => {
      e.preventDefault();
      feedbackDialog.close();
    });
  }

  if (feedbackForm) {
    feedbackForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const message = feedbackMessage.value.trim();
      const name = feedbackName.value.trim();
      if (!message) return;

      try {
        const res = await fetch("/api/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message,
            name: name || null,
          }),
        });
        if (!res.ok) {
          const body = await res.json().catch(() => ({}));
          throw new Error(
            typeof body.detail === "string"
              ? body.detail
              : "Feedback konnte nicht gesendet werden.",
          );
        }
        feedbackStatus.textContent = "Vielen Dank! Ihr Feedback wurde gespeichert.";
        feedbackStatus.hidden = false;
        feedbackForm.reset();
        setTimeout(() => feedbackDialog.close(), 1200);
      } catch (err) {
        feedbackStatus.textContent = err.message;
        feedbackStatus.hidden = false;
      }
    });
  }
});
