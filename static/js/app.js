(function () {
  "use strict";

  var modal = document.getElementById("upload-modal");
  var form = document.getElementById("upload-form");
  var input = document.getElementById("file-input");
  var drop = document.getElementById("drop");
  var errorBox = document.getElementById("upload-error");
  var submit = document.getElementById("upload-submit");
  if (!modal || !form) return;

  var csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;

  function open() {
    modal.hidden = false;
    errorBox.hidden = true;
  }
  function close() {
    modal.hidden = true;
    form.reset();
    drop.classList.remove("has-file", "is-over");
  }
  function showError(message) {
    errorBox.textContent = message;
    errorBox.hidden = false;
  }

  document.querySelectorAll("[data-open-upload]").forEach(function (btn) {
    btn.addEventListener("click", open);
  });
  document.querySelectorAll("[data-close-upload]").forEach(function (btn) {
    btn.addEventListener("click", close);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !modal.hidden) close();
  });

  input.addEventListener("change", function () {
    var has = input.files && input.files.length > 0;
    drop.classList.toggle("has-file", has);
    errorBox.hidden = true;
  });

  ["dragenter", "dragover"].forEach(function (name) {
    drop.addEventListener(name, function (event) {
      event.preventDefault();
      drop.classList.add("is-over");
    });
  });
  ["dragleave", "drop"].forEach(function (name) {
    drop.addEventListener(name, function (event) {
      event.preventDefault();
      drop.classList.remove("is-over");
    });
  });
  drop.addEventListener("drop", function (event) {
    if (event.dataTransfer && event.dataTransfer.files.length) {
      input.files = event.dataTransfer.files;
      drop.classList.add("has-file");
      errorBox.hidden = true;
    }
  });

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!input.files || !input.files.length) {
      showError("Choose a file first.");
      return;
    }
    submit.disabled = true;
    submit.textContent = "Importing…";
    var body = new FormData();
    body.append("file", input.files[0]);
    var endpoint = form.getAttribute("action");
    if (!endpoint) {
      showError("The import form is missing its destination. Reload the page and try again.");
      submit.disabled = false;
      submit.textContent = "Import as document";
      return;
    }
    fetch(endpoint, {
      method: "POST",
      headers: { "X-CSRFToken": csrf },
      body: body
    })
      .then(function (response) {
        return response
          .json()
          .catch(function () {
            throw new Error(
              response.status === 403
                ? "The page went stale. Reload and try the import again."
                : "The server refused that import (" + response.status + ")."
            );
          })
          .then(function (data) {
            return { ok: response.ok, data: data };
          });
      })
      .then(function (result) {
        if (result.ok && result.data.ok) {
          window.location.href = result.data.redirect;
          return;
        }
        showError((result.data && result.data.error) || "That import didn't work.");
      })
      .catch(function (error) {
        showError(
          error && error.message
            ? error.message
            : "Couldn't reach the server. Check your connection and try again."
        );
      })
      .then(function () {
        submit.disabled = false;
        submit.textContent = "Import as document";
      });
  });
})();
