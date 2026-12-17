(function () {
  "use strict";

  var form = document.getElementById("signin-form");
  if (!form) return;

  var username = form.querySelector("input[name=username]");
  var password = form.querySelector("input[name=password]");
  var toggle = document.getElementById("pw-toggle");
  var errorBox = document.getElementById("auth-error");
  var submit = form.querySelector("button[type=submit]");

  function clearError() {
    if (errorBox) errorBox.hidden = true;
  }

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

  // The failure message goes away as soon as the person changes anything.
  [username, password].forEach(function (field) {
    if (!field) return;
    ["input", "change"].forEach(function (name) {
      field.addEventListener(name, clearError);
    });
  });

  // Tapping a card fills both fields.
  function fill(card) {
    if (username) username.value = card.dataset.username || "";
    if (password) {
      password.value = card.dataset.password || "";
      password.type = "password";
      if (toggle) {
        toggle.textContent = "Show";
        toggle.setAttribute("aria-pressed", "false");
      }
    }
    clearError();
    if (submit) submit.focus();
  }

  form.querySelectorAll(".acct-card").forEach(function (card) {
    card.addEventListener("click", function (event) {
      if (event.target.closest(".acct-copy")) return;
      fill(card);
    });
    card.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        if (event.target.closest(".acct-copy")) return;
        event.preventDefault();
        fill(card);
      }
    });
  });

  // Copy controls. execCommand runs inside the click, so the feedback is immediate and true.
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

  form.querySelectorAll("[data-copy]").forEach(function (button) {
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

    button.addEventListener("click", function (event) {
      event.stopPropagation();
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
