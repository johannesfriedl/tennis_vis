/**
 * App-eigene Dialoge (ersetzt alert/confirm/prompt).
 */
(function initAppDialogs() {
  const confirmDialog = document.getElementById("confirm-dialog");
  const confirmTitle = document.getElementById("confirm-dialog-title");
  const confirmMessage = document.getElementById("confirm-dialog-message");
  const confirmActions = document.getElementById("confirm-dialog-actions");

  let resolvePending = null;

  function closeDialog() {
    if (confirmDialog?.open) confirmDialog.close();
    resolvePending = null;
  }

  function showDialog({ title, message, choices }) {
    if (!confirmDialog) return Promise.resolve(null);

    return new Promise((resolve) => {
      if (resolvePending) {
        resolvePending(null);
      }
      resolvePending = resolve;

      confirmTitle.textContent = title;
      confirmMessage.textContent = message;
      confirmActions.innerHTML = "";

      choices.forEach((choice) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = choice.label;
        if (choice.variant === "danger") {
          btn.className = "btn btn-danger";
        } else if (choice.primary) {
          btn.className = "btn btn-primary";
        } else {
          btn.className = "btn btn-secondary";
        }
        btn.addEventListener("click", () => {
          const fn = resolvePending;
          resolvePending = null;
          confirmDialog.close();
          fn(choice.id);
        });
        confirmActions.appendChild(btn);
      });

      confirmDialog.showModal();
    });
  }

  confirmDialog?.addEventListener("cancel", (e) => {
    e.preventDefault();
    if (resolvePending) {
      const fn = resolvePending;
      resolvePending = null;
      fn(null);
    }
    confirmDialog.close();
  });

  confirmDialog?.addEventListener("close", () => {
    if (resolvePending) {
      const fn = resolvePending;
      resolvePending = null;
      fn(null);
    }
  });

  window.AppDialogs = {
    showMessage(title, message) {
      return showDialog({
        title: title || "Hinweis",
        message,
        choices: [{ id: "ok", label: "Schließen", variant: "primary", primary: true }],
      });
    },

    showConfirm({ title, message, confirmLabel = "Ja", cancelLabel = "Nein" }) {
      return showDialog({
        title,
        message,
        choices: [
          { id: true, label: confirmLabel, variant: "primary", primary: true },
          { id: false, label: cancelLabel, variant: "secondary" },
        ],
      }).then((id) => id === true);
    },

    showChoice({ title, message, choices }) {
      return showDialog({
        title,
        message,
        choices: [...choices, { id: null, label: "Abbrechen", variant: "secondary" }],
      });
    },
  };
})();
