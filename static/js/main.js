/* static/js/main.js
   Client-side helpers for TriageAI:
   - flash auto-hide
   - mobile sidebar
   - assessment submit via fetch (reliable POST + loading overlay)
   - report download
*/

(function () {
  "use strict";

  // Auto-hide flash toasts
  var flashStack = document.getElementById("flashStack");
  if (flashStack) {
    setTimeout(function () {
      flashStack.style.transition = "opacity 0.4s ease";
      flashStack.style.opacity = "0";
      setTimeout(function () {
        if (flashStack.parentNode) {
          flashStack.parentNode.removeChild(flashStack);
        }
      }, 400);
    }, 4200);
  }

  // Mobile sidebar + backdrop
  var menuToggle = document.getElementById("menuToggle");
  var sidebar = document.getElementById("sidebar");
  var backdrop = document.getElementById("sidebarBackdrop");

  function closeSidebar() {
    if (!sidebar) return;
    sidebar.classList.remove("open");
    if (backdrop) backdrop.hidden = true;
  }

  function openSidebar() {
    if (!sidebar) return;
    sidebar.classList.add("open");
    if (backdrop) backdrop.hidden = false;
  }

  if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", function () {
      if (sidebar.classList.contains("open")) {
        closeSidebar();
      } else {
        openSidebar();
      }
    });

    sidebar.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        if (window.innerWidth <= 980) closeSidebar();
      });
    });
  }

  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }

  // Assessment: submit with fetch so the POST always reaches Flask
  var assessmentForm = document.getElementById("assessmentForm");
  var loadingOverlay = document.getElementById("loadingOverlay");
  if (assessmentForm && loadingOverlay) {
    // Ensure overlay starts hidden (CSS bug previously kept it visible)
    loadingOverlay.hidden = true;
    loadingOverlay.classList.remove("is-visible");

    assessmentForm.addEventListener("submit", function (event) {
      event.preventDefault();

      if (!assessmentForm.reportValidity()) {
        return;
      }

      loadingOverlay.hidden = false;
      loadingOverlay.classList.add("is-visible");

      var btn = document.getElementById("submitAssessment");
      var originalLabel = btn ? btn.textContent : "";
      if (btn) {
        btn.disabled = true;
        btn.textContent = "Analyzing…";
      }

      var formData = new FormData(assessmentForm);

      fetch(assessmentForm.action || "/assessment", {
        method: "POST",
        body: formData,
        credentials: "same-origin",
        redirect: "follow",
      })
        .then(function (response) {
          // Successful triage redirects to /output/<id>
          if (response.redirected && response.url) {
            window.location.href = response.url;
            return null;
          }

          if (response.ok) {
            // Validation error re-renders the assessment page HTML
            return response.text().then(function (html) {
              document.open();
              document.write(html);
              document.close();
            });
          }

          throw new Error("Server returned " + response.status);
        })
        .catch(function (err) {
          loadingOverlay.hidden = true;
          loadingOverlay.classList.remove("is-visible");
          if (btn) {
            btn.disabled = false;
            btn.textContent = originalLabel || "Run Triage Assessment";
          }
          alert(
            "Assessment could not complete.\n\n" +
              (err && err.message ? err.message : String(err)) +
              "\n\nCheck the Flask terminal for details."
          );
        });
    });
  }

  // Download assessment report as .txt
  var downloadBtn = document.getElementById("downloadReport");
  var reportContent = document.getElementById("reportContent");
  if (downloadBtn && reportContent) {
    downloadBtn.addEventListener("click", function () {
      var text = reportContent.innerText || reportContent.textContent || "";
      text = text.replace(/Download Report[\s\S]*$/, "").trim();
      text =
        "AI Emergency Triage Assistant — Assessment Report\n" +
        "================================================\n\n" +
        text +
        "\n\nDisclaimer: Decision support only. Not a medical diagnosis.\n";

      var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = "triage-report.txt";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    });
  }
})();
