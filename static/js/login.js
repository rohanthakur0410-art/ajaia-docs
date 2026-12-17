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
    button.addEventListener("click", function () {
      var text = button.dataset.copy || "";
      var done = function () {
        button.textContent = "Copied";
        button.classList.add("is-copied");
        window.setTimeout(function () {
          button.textContent = original;
          button.classList.remove("is-copied");
        }, 1600);
      };
      var fallback = function () {
        var area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try { document.execCommand("copy"); } catch (e) {}
        document.body.removeChild(area);
        done();
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(fallback);
      } else {
        fallback();
      }
    });
  });
})();
