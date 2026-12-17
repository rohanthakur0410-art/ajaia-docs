(function () {
  "use strict";

  var form = document.getElementById("signin-form");
  if (!form) return;

  var username = form.querySelector("input[name=username]");
  var password = form.querySelector("input[name=password]");
  var toggle = document.getElementById("pw-toggle");
  var errorBox = document.getElementById("auth-error");

  // Show / hide the password.
  if (toggle && password) {
    toggle.addEventListener("click", function () {
      var showing = password.type === "text";
      password.type = showing ? "password" : "text";
      toggle.textContent = showing ? "Show" : "Hide";
      toggle.setAttribute("aria-pressed", showing ? "false" : "true");
      password.focus();
    });
  }

  // Tapping a review account fills both fields.
  form.querySelectorAll(".demo-fill").forEach(function (row) {
    row.addEventListener("click", function () {
      if (username) username.value = row.dataset.username || "";
      if (password) {
        password.value = row.dataset.password || "";
        password.type = "password";
        if (toggle) {
          toggle.textContent = "Show";
          toggle.setAttribute("aria-pressed", "false");
        }
      }
      if (errorBox) errorBox.hidden = true;
      var submit = form.querySelector("button[type=submit]");
      if (submit) submit.focus();
    });
  });

  // Copy a username and password in one tap.
  form.querySelectorAll(".demo-copy").forEach(function (button) {
    var original = button.textContent;
    var timer = null;

    function flash(label, ok) {
      button.textContent = label;
      button.classList.toggle("is-copied", ok);
      button.classList.toggle("is-failed", !ok);
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        button.textContent = original;
        button.classList.remove("is-copied", "is-failed");
      }, 1600);
    }

    // execCommand runs inside the click, so the feedback is immediate and true.
    function copySynchronously(text) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.top = "-1000px";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try {
        ok = document.execCommand("copy");
      } catch (error) {
        ok = false;
      }
      document.body.removeChild(area);
      return ok;
    }

    button.addEventListener("click", function () {
      var text = button.dataset.copy || "";
      if (copySynchronously(text)) {
        flash("Copied", true);
        return;
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(
          function () { flash("Copied", true); },
          function () { flash("Press Ctrl+C", false); }
        );
        return;
      }
      flash("Press Ctrl+C", false);
    });
  });
})();
