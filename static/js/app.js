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

/* ---------------------------------------------------------------- row actions */

(function () {
  "use strict";

  var csrfField = document.querySelector("[name=csrfmiddlewaretoken]");
  var csrf = csrfField ? csrfField.value : "";
  var openMenu = null;

  function closeMenus(except) {
    document.querySelectorAll("[data-menu-list]").forEach(function (list) {
      if (list === except) return;
      list.hidden = true;
      var toggle = list.parentElement.querySelector("[data-menu-toggle]");
      if (toggle) toggle.setAttribute("aria-expanded", "false");
    });
    if (openMenu !== except) openMenu = null;
  }

  document.querySelectorAll("[data-menu-toggle]").forEach(function (toggle) {
    toggle.addEventListener("click", function (event) {
      event.preventDefault();
      event.stopPropagation();
      var list = toggle.parentElement.querySelector("[data-menu-list]");
      var willOpen = list.hidden;
      closeMenus(list);
      list.hidden = !willOpen;
      toggle.setAttribute("aria-expanded", willOpen ? "true" : "false");
      openMenu = willOpen ? list : null;
    });
  });

  document.addEventListener("click", function () { closeMenus(null); });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeMenus(null);
  });

  // Rename straight from the list.
  document.querySelectorAll("[data-rename-url]").forEach(function (button) {
    button.addEventListener("click", function (event) {
      event.stopPropagation();
      closeMenus(null);
      var wrap = button.closest(".doc-row-wrap");
      var titleEl = wrap.querySelector("[data-title]");
      var link = wrap.querySelector("[data-doc-link]");
      if (!titleEl || titleEl.dataset.editing === "1") return;

      var previous = titleEl.textContent;
      var input = document.createElement("input");
      input.type = "text";
      input.className = "row-rename-input";
      input.value = previous;
      input.maxLength = 200;
      titleEl.dataset.editing = "1";
      titleEl.replaceWith(input);
      input.focus();
      input.select();
      if (link) link.setAttribute("href", "javascript:void(0)");

      var finished = false;

      function restore(text) {
        var span = document.createElement("span");
        span.className = "doc-title";
        span.setAttribute("data-title", "");
        span.textContent = text;
        input.replaceWith(span);
        if (link) link.setAttribute("href", link.dataset.href || link.getAttribute("href"));
        button.dataset.currentTitle = text;
      }

      function commit() {
        if (finished) return;
        var next = input.value.trim();
        if (!next || next === previous) {
          finished = true;
          restore(previous);
          return;
        }
        finished = true;
        fetch(button.dataset.renameUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
          body: JSON.stringify({ title: next })
        })
          .then(function (response) {
            return response.json().then(function (data) {
              return { ok: response.ok, data: data };
            });
          })
          .then(function (result) {
            if (!result.ok || !result.data.ok) throw new Error(result.data && result.data.error);
            restore(result.data.title);
            var del = wrap.querySelector("[data-delete-url]");
            if (del) del.dataset.docTitle = result.data.title;
          })
          .catch(function () {
            restore(previous);
          });
      }

      input.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
          event.preventDefault();
          commit();
        }
        if (event.key === "Escape") {
          finished = true;
          restore(previous);
        }
      });
      input.addEventListener("blur", commit);
      input.addEventListener("click", function (event) { event.stopPropagation(); });
    });
  });

  // Delete, behind a confirmation.
  var modal = document.getElementById("delete-modal");
  var deleteForm = document.getElementById("delete-form");
  var deleteName = document.getElementById("delete-name");

  document.querySelectorAll("[data-delete-url]").forEach(function (button) {
    button.addEventListener("click", function (event) {
      event.stopPropagation();
      closeMenus(null);
      if (!modal || !deleteForm) return;
      deleteForm.setAttribute("action", button.dataset.deleteUrl);
      if (deleteName) deleteName.textContent = button.dataset.docTitle || "This document";
      modal.hidden = false;
    });
  });

  if (modal) {
    document.querySelectorAll("[data-close-delete]").forEach(function (button) {
      button.addEventListener("click", function () { modal.hidden = true; });
    });
    modal.addEventListener("click", function (event) {
      if (event.target === modal) modal.hidden = true;
    });
  }
})();

/* ---------------------------------------------------------------- title filter */

(function () {
  "use strict";

  var input = document.getElementById("doc-filter");
  if (!input) return;

  var rows = Array.prototype.slice.call(document.querySelectorAll(".doc-row-wrap"));
  var empty = document.getElementById("filter-empty");
  var clear = document.getElementById("clear-filter");

  function apply() {
    var term = input.value.trim().toLowerCase();
    var shown = 0;
    rows.forEach(function (row) {
      var titleEl = row.querySelector("[data-title]");
      var title = titleEl ? titleEl.textContent.toLowerCase() : "";
      var match = !term || title.indexOf(term) !== -1;
      row.hidden = !match;
      if (match) shown += 1;
    });
    if (empty) empty.hidden = shown !== 0 || !term;
    var counter = document.getElementById("doc-count");
    if (counter) {
      counter.textContent = term
        ? shown + " of " + rows.length + " documents"
        : rows.length + " document" + (rows.length === 1 ? "" : "s");
    }
  }

  input.addEventListener("input", apply);
  if (clear) {
    clear.addEventListener("click", function () {
      input.value = "";
      apply();
      input.focus();
    });
  }
  document.addEventListener("keydown", function (event) {
    if (event.key === "/" && document.activeElement !== input) {
      event.preventDefault();
      input.focus();
    }
  });
})();
