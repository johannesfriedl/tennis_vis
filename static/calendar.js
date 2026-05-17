document.addEventListener("DOMContentLoaded", async () => {
  const cfg = window.APP_CONFIG;
  const calendarEl = document.getElementById("calendar");
  const dialog = document.getElementById("booking-dialog");
  const form = document.getElementById("booking-form");
  const titleInput = document.getElementById("booking-title");
  const categorySelect = document.getElementById("booking-category");
  const courtLabel = document.getElementById("booking-court-label");
  const startTimeInput = document.getElementById("booking-start-time");
  const durationSelect = document.getElementById("booking-duration");
  const timeSummary = document.getElementById("booking-time-summary");
  const deleteBtn = document.getElementById("booking-delete");
  const cancelBtn = document.getElementById("booking-cancel");
  const dialogTitle = document.getElementById("booking-dialog-title");
  const recurrenceField = document.getElementById("recurrence-field");
  const recurrenceWeekly = document.getElementById("booking-recurrence-weekly");
  const recurrenceEndField = document.getElementById("recurrence-end-field");
  const recurrenceEndInput = document.getElementById("booking-recurrence-end");
  let undoBtn = null;

  const undoIconSvg = `
    <svg class="btn-undo-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M9 14 4 9l5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M20 20v-7a4 4 0 0 0-4-4H4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>`;

  const maxDurationHours = cfg.dayEndHour - cfg.dayStartHour;
  const timeStepSec = cfg.slotMinutes * 60;

  let categories = [];
  let pendingSelection = null;
  let editingEvent = null;
  let dialogDate = null;
  let calendar = null;

  function parseErrorDetail(detail) {
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      return detail[0].msg || "Ungültige Eingabe.";
    }
    return "Anfrage fehlgeschlagen.";
  }

  async function api(url, options = {}) {
    let res;
    try {
      res = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...options,
      });
    } catch {
      throw new Error("Verbindung zum Server fehlgeschlagen.");
    }
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(parseErrorDetail(body.detail));
    }
    if (res.status === 204) return null;
    return res.json();
  }

  function showError(message) {
    if (window.AppDialogs) {
      window.AppDialogs.showMessage("Hinweis", message);
    } else {
      alert(message);
    }
  }

  function toLocalISOString(date) {
    return `${toDateInputValue(date)}T${toTimeInputValue(date)}:00`;
  }

  function getCategoryName(categoryId) {
    const cat = categories.find((c) => c.id === Number(categoryId));
    return cat?.name || "";
  }

  function renderEventContent(arg) {
    const start = arg.event.start;
    const end = arg.event.end;
    if (!start || !end) return;

    const timeLine = document.createElement("div");
    timeLine.className = "fc-event-time";
    timeLine.textContent = `${formatTime(start)} – ${formatTime(end)}`;

    const categoryName =
      arg.event.extendedProps.categoryName ||
      getCategoryName(arg.event.extendedProps.categoryId);
    const name = arg.event.title || "";
    const detailLine = categoryName ? `${categoryName} – ${name}` : name;

    const detailEl = document.createElement("motion");
    detailEl.className = "fc-event-detail";
    detailEl.textContent = detailLine;

    const wrap = document.createElement("motion");
    wrap.className = "fc-event-custom";
    wrap.append(timeLine, detailEl);

    return { domNodes: [wrap] };
  }

  async function refreshUndoState() {
    if (!undoBtn) return;
    try {
      const data = await api("/api/history/can-undo");
      undoBtn.disabled = !data.can_undo;
    } catch {
      undoBtn.disabled = true;
    }
  }

  async function handleUndo() {
    if (!undoBtn || undoBtn.disabled) return;
    try {
      await api("/api/history/undo", { method: "POST" });
      calendar.refetchEvents();
      await refreshUndoState();
    } catch (err) {
      showError(err.message);
    }
  }

  function setupUndoButton() {
    undoBtn = calendarEl.querySelector(".fc-undo-button");
    if (!undoBtn) return;
    undoBtn.classList.add("btn-undo");
    undoBtn.setAttribute("aria-label", "Letzte Aktion rückgängig");
    undoBtn.title = "Rückgängig";
    undoBtn.innerHTML = undoIconSvg;
  }

  function pad2(n) {
    return String(n).padStart(2, "0");
  }

  function formatTime(date) {
    return `${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
  }

  function formatHourLabel(hours) {
    return hours === 1 ? "1 Stunde" : `${hours} Stunden`;
  }

  function toTimeInputValue(date) {
    return formatTime(date);
  }

  function toDateInputValue(date) {
    return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`;
  }

  function populateDurationOptions() {
    durationSelect.innerHTML = "";
    for (let h = 1; h <= maxDurationHours; h += 1) {
      const opt = document.createElement("option");
      opt.value = String(h);
      opt.textContent = formatHourLabel(h);
      durationSelect.appendChild(opt);
    }
  }

  function configureTimeInput() {
    startTimeInput.min = `${pad2(cfg.dayStartHour)}:00`;
    startTimeInput.max = `${pad2(cfg.dayEndHour - 1)}:00`;
    startTimeInput.step = String(timeStepSec);
  }

  function populateCategories() {
    categorySelect.innerHTML = categories
      .map((c) => `<option value="${c.id}">${c.name}</option>`)
      .join("");
  }

  function getMaxDurationForStart(startHour, startMinute) {
    const startTotal = startHour * 60 + startMinute;
    const endTotal = cfg.dayEndHour * 60;
    const available = endTotal - startTotal;
    return Math.max(1, Math.min(maxDurationHours, Math.floor(available / 60)));
  }

  function clampDurationToStart() {
    const [h, m] = startTimeInput.value.split(":").map(Number);
    const maxDur = getMaxDurationForStart(h, m);
    const current = parseInt(durationSelect.value, 10) || 1;

    durationSelect.innerHTML = "";
    for (let hours = 1; hours <= maxDur; hours += 1) {
      const opt = document.createElement("option");
      opt.value = String(hours);
      opt.textContent = formatHourLabel(hours);
      durationSelect.appendChild(opt);
    }

    durationSelect.value = String(Math.min(current, maxDur));
    updateTimeSummary();
  }

  function getDialogRange() {
    const [h, m] = startTimeInput.value.split(":").map(Number);
    const hours = parseInt(durationSelect.value, 10);
    const start = new Date(dialogDate);
    start.setHours(h, m, 0, 0);
    const end = new Date(start.getTime() + hours * 60 * 60 * 1000);
    return { start, end, hours };
  }

  function updateTimeSummary() {
    const { start, end, hours } = getDialogRange();
    timeSummary.textContent = `${formatTime(start)} – ${formatTime(end)} Uhr (${formatHourLabel(hours)})`;
  }

  function setDialogTimes(start, end) {
    const durationMs = end.getTime() - start.getTime();
    const hours = Math.max(1, Math.round(durationMs / (60 * 60 * 1000)));
    startTimeInput.value = toTimeInputValue(start);
    clampDurationToStart();
    const maxDur = parseInt(
      durationSelect.options[durationSelect.options.length - 1]?.value || "1",
      10,
    );
    durationSelect.value = String(Math.min(hours, maxDur));
    updateTimeSummary();
  }

  function resetRecurrenceFields() {
    recurrenceWeekly.checked = false;
    recurrenceEndField.hidden = true;
    recurrenceEndInput.value = "";
  }

  function setDefaultRecurrenceEnd() {
    const base = dialogDate ? new Date(dialogDate) : new Date();
    const endDefault = new Date(base);
    endDefault.setMonth(endDefault.getMonth() + 2);
    recurrenceEndInput.value = toDateInputValue(endDefault);
  }

  function isSeriesEvent(event) {
    return Boolean(event?.extendedProps?.seriesId || event?.extendedProps?.recurring);
  }

  async function askSeriesScope(actionLabel) {
    const verb = actionLabel === "Löschen" ? "löschen" : "bearbeiten";
    const result = await window.AppDialogs.showChoice({
      title:
        actionLabel === "Löschen" ? "Serienbuchung löschen" : "Serienbuchung bearbeiten",
      message: `Was möchten Sie ${verb}?`,
      choices: [
        {
          id: "series",
          label: `Gesamte Serie ${verb}`,
          variant: actionLabel === "Löschen" ? "danger" : "primary",
          primary: actionLabel !== "Löschen",
        },
        {
          id: "single",
          label: "Nur diesen Termin",
          variant: actionLabel === "Löschen" ? "danger" : "secondary",
        },
      ],
    });
    return result === "series" || result === "single" ? result : null;
  }

  async function confirmDelete(isSeries) {
    if (isSeries) {
      return askSeriesScope("Löschen");
    }
    const confirmed = await window.AppDialogs.showConfirm({
      title: "Platzbuchung löschen",
      message: "Möchten Sie diese Platzbuchung wirklich löschen?",
      confirmLabel: "Ja, löschen",
      cancelLabel: "Nein",
    });
    return confirmed ? "single" : null;
  }

  function openDialog({ mode, event = null, start, end, resourceId, courtTitle }) {
    editingEvent = event;
    pendingSelection = mode === "create" ? { resourceId, courtTitle } : null;
    dialogDate = start
      ? new Date(start)
      : event
        ? new Date(event.start)
        : new Date(calendar.getDate());

    dialogTitle.textContent = mode === "create" ? "Neue Buchung" : "Buchung bearbeiten";
    deleteBtn.hidden = mode === "create";
    recurrenceField.hidden = mode === "edit";

    if (courtTitle) {
      courtLabel.textContent = courtTitle;
      courtLabel.hidden = false;
    } else {
      courtLabel.hidden = true;
    }

    if (mode === "edit" && event) {
      titleInput.value = event.title;
      categorySelect.value = String(event.extendedProps.categoryId);
      const resource = event.getResources()[0];
      if (resource) {
        courtLabel.textContent = resource.title;
        courtLabel.hidden = false;
      }
      setDialogTimes(event.start, event.end);
    } else {
      titleInput.value = "";
      categorySelect.selectedIndex = 0;
      setDialogTimes(start, end);
      resetRecurrenceFields();
    }

    dialog.showModal();
    titleInput.focus();
  }

  function closeDialog() {
    dialog.close();
    editingEvent = null;
    pendingSelection = null;
    dialogDate = null;
  }

  function getCourtId(event) {
    const fromResource = event.getResources()[0]?.id;
    if (fromResource) return parseInt(fromResource, 10);
    if (event.resourceId) return parseInt(event.resourceId, 10);
    if (event.resourceIds?.[0]) return parseInt(event.resourceIds[0], 10);
    return parseInt(event.extendedProps.courtId, 10);
  }

  function buildUpdatePayload(event, start, end, title, categoryId, scope) {
    return {
      court_id: getCourtId(event),
      category_id: categoryId,
      title,
      start: toLocalISOString(start),
      end: toLocalISOString(end),
      scope,
    };
  }

  function buildCreatePayload(courtId, categoryId, title, start, end) {
    const payload = {
      court_id: courtId,
      category_id: categoryId,
      title,
      start: toLocalISOString(start),
      end: toLocalISOString(end),
      recurrence: "none",
    };
    if (recurrenceWeekly.checked) {
      payload.recurrence = "weekly";
      const [y, mo, d] = recurrenceEndInput.value.split("-").map(Number);
      const recurrenceEnd = new Date(y, mo - 1, d, 23, 59, 59);
      payload.recurrence_end = toLocalISOString(recurrenceEnd);
    }
    return payload;
  }

  async function persistEventMove(info) {
    let scope = "single";
    if (isSeriesEvent(info.event)) {
      scope = await askSeriesScope("Änderung");
      if (!scope) {
        info.revert();
        return;
      }
    }
    const { start, end } = { start: info.event.start, end: info.event.end };
    try {
      await api(`/api/bookings/${info.event.id}`, {
        method: "PUT",
        body: JSON.stringify(
          buildUpdatePayload(
            info.event,
            start,
            end,
            info.event.title,
            Number(info.event.extendedProps.categoryId),
            scope,
          ),
        ),
      });
      if (scope === "series") {
        calendar.refetchEvents();
      }
      await refreshUndoState();
    } catch (err) {
      info.revert();
      showError(err.message);
    }
  }

  recurrenceWeekly.addEventListener("change", () => {
    const enabled = recurrenceWeekly.checked;
    recurrenceEndField.hidden = !enabled;
    if (enabled) {
      if (!recurrenceEndInput.value) setDefaultRecurrenceEnd();
    } else {
      recurrenceEndInput.value = "";
    }
  });

  startTimeInput.addEventListener("change", clampDurationToStart);
  durationSelect.addEventListener("change", updateTimeSummary);

  try {
    const [courtsRes, categoriesRes] = await Promise.all([
      fetch("/api/courts"),
      fetch("/api/categories"),
    ]);

    if (!courtsRes.ok || !categoriesRes.ok) {
      throw new Error("Daten konnten nicht geladen werden.");
    }

    const resources = await courtsRes.json();
    categories = await categoriesRes.json();
    populateCategories();
    populateDurationOptions();
    configureTimeInput();

    calendar = new FullCalendar.Calendar(calendarEl, {
      schedulerLicenseKey: "CC-Attribution-NonCommercial-NoDerivatives",
      locale: "de",
      initialView: "resourceTimeGridDay",
      customButtons: {
        undo: {
          text: "",
          hint: "Letzte Aktion rückgängig",
          click: handleUndo,
        },
      },
      headerToolbar: {
        left: "prev,next today undo",
        center: "title",
        right: "",
      },
      titleFormat: {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric",
      },
      resources,
      events: async (info, success, failure) => {
        try {
          const params = new URLSearchParams({
            start: info.startStr,
            end: info.endStr,
          });
          const res = await fetch(`/api/bookings?${params}`);
          if (!res.ok) throw new Error();
          success(await res.json());
        } catch {
          failure(new Error("Buchungen konnten nicht geladen werden."));
        }
      },
      allDaySlot: false,
      slotMinTime: cfg.dayStart,
      slotMaxTime: cfg.dayEnd,
      slotDuration: cfg.slotDuration,
      height: "100%",
      expandRows: true,
      nowIndicator: true,
      editable: true,
      selectable: true,
      selectMirror: true,
      eventContent: renderEventContent,
      eventClick(info) {
        info.jsEvent.preventDefault();
        openDialog({ mode: "edit", event: info.event });
      },
      select(info) {
        calendar.unselect();
        openDialog({
          mode: "create",
          start: info.start,
          end: info.end,
          resourceId: info.resource?.id,
          courtTitle: info.resource?.title,
        });
      },
      eventDrop: persistEventMove,
      eventResize: persistEventMove,
    });

    calendar.render();
    setupUndoButton();
    await refreshUndoState();
    calendar.updateSize();
    window.addEventListener("resize", () => calendar.updateSize());
    window.addEventListener("club-news-layout", () => calendar.updateSize());

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const title = titleInput.value.trim();
      const categoryId = parseInt(categorySelect.value, 10);
      const { start, end } = getDialogRange();

      try {
        if (editingEvent) {
          let scope = "single";
          if (isSeriesEvent(editingEvent)) {
            scope = await askSeriesScope("Änderung");
            if (!scope) return;
          }
          const updated = await api(`/api/bookings/${editingEvent.id}`, {
            method: "PUT",
            body: JSON.stringify(
              buildUpdatePayload(editingEvent, start, end, title, categoryId, scope),
            ),
          });
          if (scope === "series") {
            calendar.refetchEvents();
          } else {
            editingEvent.setProp("title", updated.title);
            editingEvent.setExtendedProp("categoryId", categoryId);
            editingEvent.setExtendedProp("categoryName", getCategoryName(categoryId));
            editingEvent.setProp("backgroundColor", updated.backgroundColor);
            editingEvent.setProp("borderColor", updated.borderColor);
            editingEvent.setDates(start, end);
          }
        } else if (pendingSelection) {
          await api("/api/bookings", {
            method: "POST",
            body: JSON.stringify(
              buildCreatePayload(
                parseInt(pendingSelection.resourceId, 10),
                categoryId,
                title,
                start,
                end,
              ),
            ),
          });
          calendar.refetchEvents();
        }
        closeDialog();
        await refreshUndoState();
      } catch (err) {
        showError(err.message);
      }
    });

    deleteBtn.addEventListener("click", async () => {
      if (!editingEvent) return;
      const scope = await confirmDelete(isSeriesEvent(editingEvent));
      if (!scope) return;

      try {
        await api(`/api/bookings/${editingEvent.id}?scope=${scope}`, {
          method: "DELETE",
        });
        if (scope === "series") {
          calendar.refetchEvents();
        } else {
          editingEvent.remove();
        }
        closeDialog();
        await refreshUndoState();
      } catch (err) {
        showError(err.message);
      }
    });

    cancelBtn.addEventListener("click", closeDialog);
    dialog.addEventListener("cancel", (e) => {
      e.preventDefault();
      closeDialog();
    });
  } catch (err) {
    calendarEl.innerHTML = `<p class="calendar-error">${err.message}</p>`;
  }
});
