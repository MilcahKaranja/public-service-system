/* CitizenConnect front-end behaviour (no external services). */
(function () {
  "use strict";

  // ---- Confirmation dialog for important actions --------------------------
  // Any <form data-confirm="..."> or <button data-confirm="..."> asks first,
  // using a Bootstrap modal instead of the blocking browser confirm().
  const modalEl = document.getElementById("confirmModal");
  let pendingForm = null;
  if (modalEl && window.bootstrap) {
    const modal = new bootstrap.Modal(modalEl);
    const body = modalEl.querySelector("[data-confirm-body]");
    const ok = modalEl.querySelector("[data-confirm-ok]");

    document.addEventListener("submit", function (event) {
      const form = event.target;
      const submitter = event.submitter;
      const message = (submitter && submitter.dataset.confirm) || form.dataset.confirm;
      if (!message || form.dataset.confirmed === "1") return;
      event.preventDefault();
      pendingForm = form;
      body.textContent = message;
      ok.className = "btn " + ((submitter && submitter.dataset.confirmVariant) || form.dataset.confirmVariant || "btn-primary");
      modal.show();
    });

    ok.addEventListener("click", function () {
      if (!pendingForm) return;
      pendingForm.dataset.confirmed = "1";
      modal.hide();
      pendingForm.requestSubmit ? pendingForm.requestSubmit() : pendingForm.submit();
    });
  }

  // ---- Prevent double submission --------------------------------------------
  document.addEventListener("submit", function (event) {
    if (event.defaultPrevented) return;
    const btn = event.target.querySelector("button[type=submit][data-loading-text]");
    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>' + btn.dataset.loadingText;
    }
  });

  // ---- Character counters ------------------------------------------------------
  document.querySelectorAll("[data-counter]").forEach(function (field) {
    const target = document.getElementById(field.dataset.counter);
    const max = parseInt(field.getAttribute("maxlength") || "0", 10);
    const update = function () {
      if (target) target.textContent = field.value.length + (max ? " / " + max : "");
    };
    field.addEventListener("input", update);
    update();
  });

  // ---- Management form: show resolution box only when needed -----------------
  const statusSelect = document.getElementById("id_status");
  const resolutionGroup = document.getElementById("resolution-group");
  if (statusSelect && resolutionGroup) {
    const toggle = function () {
      resolutionGroup.classList.toggle("d-none", statusSelect.value !== "RESOLVED");
    };
    statusSelect.addEventListener("change", toggle);
    toggle();
  }

  // ---- Auto-dismiss success messages ----------------------------------------
  document.querySelectorAll(".alert-success[data-autodismiss]").forEach(function (el) {
    setTimeout(function () {
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(el).close();
    }, 6000);
  });

  // ---- Charts ------------------------------------------------------------------
  const dataEl = document.getElementById("chart-data");
  if (dataEl && window.Chart) {
    const data = JSON.parse(dataEl.textContent);
    const palette = ["#2563EB", "#16A34A", "#F59E0B", "#DC2626", "#142B4A", "#64748B", "#0EA5E9", "#9333EA"];
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.color = "#64748B";
    Chart.defaults.plugins.legend.labels.usePointStyle = true;

    const make = function (id, config) {
      const canvas = document.getElementById(id);
      if (canvas) new Chart(canvas, config);
    };
    const noData = function (values) {
      return !values.some(function (v) { return v > 0; });
    };

    make("chartStatus", {
      type: "doughnut",
      data: {
        labels: data.status.labels,
        datasets: [{ data: noData(data.status.values) ? [1] : data.status.values, backgroundColor: noData(data.status.values) ? ["#e2e8f0"] : ["#F59E0B", "#2563EB", "#16A34A"], borderWidth: 0 }],
      },
      options: { maintainAspectRatio: false, cutout: "68%", plugins: { legend: { position: "bottom" }, tooltip: { enabled: !noData(data.status.values) } } },
    });
    make("chartCategory", {
      type: "bar",
      data: { labels: data.category.labels, datasets: [{ label: "Complaints", data: data.category.values, backgroundColor: palette, borderRadius: 8, maxBarThickness: 42 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } } },
    });
    make("chartDepartment", {
      type: "bar",
      data: { labels: data.department.labels, datasets: [{ label: "Complaints", data: data.department.values, backgroundColor: "#142B4A", borderRadius: 8, maxBarThickness: 26 }] },
      options: { indexAxis: "y", maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { precision: 0 } }, y: { grid: { display: false } } } },
    });
    make("chartTrend", {
      type: "line",
      data: { labels: data.trend.labels, datasets: [{ label: "Complaints received", data: data.trend.values, borderColor: "#2563EB", backgroundColor: "rgba(37,99,235,.12)", fill: true, tension: 0.35, pointRadius: 4 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } } },
    });
  }
})();
