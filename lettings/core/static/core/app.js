// Small progressive enhancements shared by every page.
(function () {
  "use strict";

  // Mobile sidebar toggle.
  document.addEventListener("click", function (event) {
    var toggle = event.target.closest("[data-toggle-sidebar]");
    var sidebar = document.getElementById("sidebar");
    if (toggle && sidebar) {
      sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", sidebar.classList.contains("open") ? "true" : "false");
      return;
    }
    if (sidebar && sidebar.classList.contains("open") && !event.target.closest("#sidebar")) {
      sidebar.classList.remove("open");
    }
  });

  // <form data-confirm="Are you sure?"> or <button data-confirm="...">
  document.addEventListener("submit", function (event) {
    var form = event.target;
    var submitter = event.submitter;
    var message = (submitter && submitter.getAttribute("data-confirm")) || form.getAttribute("data-confirm");
    if (message && !window.confirm(message)) {
      event.preventDefault();
    }
  });

  // Copy-to-clipboard buttons: <button data-copy="RK7M3Q">Copy</button>
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-copy]");
    if (!button || !navigator.clipboard) return;
    navigator.clipboard.writeText(button.getAttribute("data-copy")).then(function () {
      var original = button.textContent;
      button.textContent = "Copied";
      setTimeout(function () { button.textContent = original; }, 1500);
    });
  });
})();
