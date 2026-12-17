(function () {
  "use strict";

  var body = document.body;
  var docId = body.dataset.docId;
  var canEdit = body.dataset.canEdit === "1";
  var saveUrl = body.dataset.saveUrl;
  var renameUrl = body.dataset.renameUrl;
  var csrfInput = document.querySelector("[name=csrfmiddlewaretoken]");
  var csrf = csrfInput ? csrfInput.value : "";

  var stateEl = document.getElementById("save-state");
  var errorEl = document.getElementById("save-error");
  var retryBtn = document.getElementById("retry-save");
  var titleInput = document.getElementById("doc-title");
  var updatedEl = document.getElementById("updated-at");
  var editorRoot = document.getElementById("editor");
  var readonlyBody = document.getElementById("readonly-body");

  function setState(state, label) {
    if (!stateEl) return;
    stateEl.dataset.state = state;
    stateEl.textContent = label;
  }

  var quill = null;
  var pending = false;
  var saving = false;
  var dirty = false;
  var debounce = null;

  if (canEdit && editorRoot && window.Quill) {
    quill = new Quill("#editor", {
      theme: "snow",
      placeholder: "Start writing. Formatting saves with the document.",
      modules: {
        toolbar: "#toolbar"
      }
    });

    var initial = document.getElementById("doc-content").value || "";
    if (initial.trim()) {
      quill.clipboard.dangerouslyPasteHTML(initial, "silent");
    }

    quill.on("text-change", function (delta, oldDelta, source) {
      if (source !== "user") return;
      dirty = true;
      setState("dirty", "Unsaved changes");
      clearTimeout(debounce);
      debounce = setTimeout(save, 1200);
    });
  } else if (readonlyBody) {
    readonlyBody.hidden = false;
    if (editorRoot) editorRoot.hidden = true;
    var toolbar = document.getElementById("toolbar");
    if (toolbar) toolbar.hidden = true;
    // A reader cannot save, so the header must not claim the document is saved.
    setState("readonly", "Read only");
  }

  function save() {
    if (!quill || saving) {
      pending = true;
      return;
    }
    saving = true;
    pending = false;
    setState("saving", "Saving…");
    if (errorEl) errorEl.hidden = true;

    fetch(saveUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf
      },
      body: JSON.stringify({ html: quill.root.innerHTML })
    })
      .then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok || !result.data.ok) {
          throw new Error((result.data && result.data.error) || "Save failed.");
        }
        dirty = false;
        setState("saved", "Saved " + result.data.saved_label);
        if (updatedEl) updatedEl.textContent = "just now";
      })
      .catch(function (error) {
        setState("error", "Not saved");
        if (errorEl) errorEl.hidden = false;
      })
      .then(function () {
        saving = false;
        if (pending) save();
      });
  }

  if (retryBtn) retryBtn.addEventListener("click", save);

  document.addEventListener("keydown", function (event) {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      save();
    }
  });

  window.addEventListener("beforeunload", function (event) {
    if (!dirty) return;
    save();
    event.preventDefault();
    event.returnValue = "";
  });

  // ---- rename
  if (titleInput && canEdit) {
    var previous = titleInput.value;

    function commitTitle() {
      var next = titleInput.value.trim();
      if (!next) {
        titleInput.value = previous;
        return;
      }
      if (next === previous) return;
      fetch(renameUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrf
        },
        body: JSON.stringify({ title: next })
      })
        .then(function (response) {
          return response.json().then(function (data) {
            return { ok: response.ok, data: data };
          });
        })
        .then(function (result) {
          if (!result.ok || !result.data.ok) {
            throw new Error();
          }
          previous = result.data.title;
          titleInput.value = result.data.title;
          document.title = result.data.title + " · Quire";
        })
        .catch(function () {
          titleInput.value = previous;
          setState("error", "Title not saved");
        });
    }

    titleInput.addEventListener("blur", commitTitle);
    titleInput.addEventListener("keydown", function (event) {
      if (event.key === "Enter") {
        event.preventDefault();
        titleInput.blur();
      }
      if (event.key === "Escape") {
        titleInput.value = previous;
        titleInput.blur();
      }
    });
  }

  // ---- sharing
  var drawer = document.getElementById("share-drawer");
  if (!drawer) return;

  function openDrawer() { drawer.hidden = false; }
  function closeDrawer() { drawer.hidden = true; }

  document.querySelectorAll("[data-open-share]").forEach(function (btn) {
    btn.addEventListener("click", openDrawer);
  });
  document.querySelectorAll("[data-close-share]").forEach(function (btn) {
    btn.addEventListener("click", closeDrawer);
  });

  var shareForm = document.getElementById("share-form");
  var shareError = document.getElementById("share-error");
  var people = document.getElementById("people");

  function showShareError(message) {
    shareError.textContent = message;
    shareError.hidden = false;
  }

  function personRow(share) {
    var li = document.createElement("li");
    li.className = "person";
    li.dataset.shareId = share.id;
    var initials = share.name
      .split(" ")
      .map(function (part) { return part.charAt(0); })
      .join("")
      .slice(0, 2)
      .toUpperCase();
    li.innerHTML =
      '<div class="avatar avatar--sm">' + initials + "</div>" +
      '<div class="person-main"><strong></strong><span></span></div>' +
      '<select class="person-role-select" data-permission-select>' +
      '<option value="view">Can view</option><option value="edit">Can edit</option></select>' +
      '<button class="link-btn link-btn--danger" type="button" data-remove-share>Remove</button>';
    li.querySelector("strong").textContent = share.name;
    li.querySelector("span").textContent = share.username;
    li.querySelector("select").value = share.permission === "Can edit" ? "edit" : "view";
    wireRow(li);
    return li;
  }

  function wireRow(li) {
    var removeBtn = li.querySelector("[data-remove-share]");
    var select = li.querySelector("[data-permission-select]");
    var shareId = li.dataset.shareId;

    removeBtn.addEventListener("click", function () {
      removeBtn.disabled = true;
      fetch("/d/" + docId + "/share/" + shareId + "/remove/", {
        method: "POST",
        headers: { "X-CSRFToken": csrf }
      })
        .then(function (response) {
          if (!response.ok) throw new Error();
          li.remove();
        })
        .catch(function () {
          removeBtn.disabled = false;
          showShareError("Couldn't remove that person. Try again.");
        });
    });

    if (select) {
      select.addEventListener("change", function () {
        var payload = new FormData();
        payload.append("permission", select.value);
        payload.append("csrfmiddlewaretoken", csrf);
        fetch("/d/" + docId + "/share/" + shareId + "/update/", {
          method: "POST",
          headers: { "X-CSRFToken": csrf },
          body: payload
        })
          .then(function (response) {
            if (!response.ok) throw new Error();
          })
          .catch(function () {
            showShareError("Couldn't change that access level.");
          });
      });
    }
  }

  people.querySelectorAll("[data-share-id]").forEach(wireRow);

  shareForm.addEventListener("submit", function (event) {
    event.preventDefault();
    shareError.hidden = true;
    var button = shareForm.querySelector("button[type=submit]");
    button.disabled = true;
    fetch(shareForm.getAttribute("action"), {
      method: "POST",
      headers: { "X-CSRFToken": csrf },
      body: new FormData(shareForm)
    })
      .then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok || !result.data.ok) {
          throw new Error((result.data && result.data.error) || "That share didn't work.");
        }
        people.appendChild(personRow(result.data.share));
        shareForm.reset();
      })
      .catch(function (error) {
        showShareError(error.message || "That share didn't work.");
      })
      .then(function () {
        button.disabled = false;
      });
  });
})();
