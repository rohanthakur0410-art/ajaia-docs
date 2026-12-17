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

  function showToast(message) {
    var stack = document.getElementById("toast-stack");
    if (!stack) return;
    var toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    stack.appendChild(toast);
    window.setTimeout(function () {
      toast.classList.add("toast--out");
      window.setTimeout(function () { toast.remove(); }, 300);
    }, 3200);
  }

  var savedAtEl = document.getElementById("last-saved");
  var lastEditorEl = document.getElementById("last-editor");
  var savedAt = savedAtEl && savedAtEl.dataset.savedAt ? new Date(savedAtEl.dataset.savedAt) : null;

  function relative(ms) {
    var seconds = Math.round(ms / 1000);
    if (seconds < 10) return "just now";
    if (seconds < 60) return seconds + " seconds ago";
    var minutes = Math.round(seconds / 60);
    if (minutes < 60) return minutes + (minutes === 1 ? " minute ago" : " minutes ago");
    var hours = Math.round(minutes / 60);
    if (hours < 24) return hours + (hours === 1 ? " hour ago" : " hours ago");
    var days = Math.round(hours / 24);
    return days + (days === 1 ? " day ago" : " days ago");
  }

  function renderSaved() {
    if (!savedAtEl || !savedAt || isNaN(savedAt.getTime())) return;
    savedAtEl.textContent = relative(Date.now() - savedAt.getTime());
  }

  if (savedAtEl) {
    renderSaved();
    window.setInterval(renderSaved, 15000);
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
        if (result.data.saved_at) {
          savedAt = new Date(result.data.saved_at);
          renderSaved();
        }
        if (lastEditorEl && result.data.editor_name) {
          lastEditorEl.textContent = result.data.editor_name;
        }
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
  var shareSubmit = document.getElementById("share-submit");
  var shareExplain = document.getElementById("share-explain");
  var permissionSelect = shareForm ? shareForm.querySelector("select[name=permission]") : null;

  function syncShareLevel() {
    if (!permissionSelect) return;
    var editing = permissionSelect.value === "edit";
    if (shareSubmit) shareSubmit.textContent = editing ? "Share as can edit" : "Share as can view";
    if (shareExplain) {
      shareExplain.textContent = editing
        ? "They will be able to change this document, and their saves will show as the last edit."
        : "They will be able to read this document but not change it.";
    }
  }

  if (permissionSelect) {
    permissionSelect.addEventListener("change", syncShareLevel);
    syncShareLevel();
  }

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
            return response.json();
          })
          .then(function (data) {
            var who = li.querySelector("strong");
            showToast(
              (who ? who.textContent : "That person") +
              " can now " + (data.permission === "Can edit" ? "edit" : "view") + " this document"
            );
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
        syncShareLevel();
        showToast(
          "Document shared with " + result.data.share.name +
          " as " + result.data.share.permission.toLowerCase()
        );
      })
      .catch(function (error) {
        showShareError(error.message || "That share didn't work.");
      })
      .then(function () {
        button.disabled = false;
      });
  });
})();

/* document menu in the editor header */
(function () {
  "use strict";
  var toggle = document.querySelector(".editor-bar-end [data-menu-toggle]");
  if (!toggle) return;
  var list = toggle.parentElement.querySelector("[data-menu-list]");
  function close() { list.hidden = true; toggle.setAttribute("aria-expanded", "false"); }
  toggle.addEventListener("click", function (event) {
    event.stopPropagation();
    list.hidden = !list.hidden;
    toggle.setAttribute("aria-expanded", list.hidden ? "false" : "true");
  });
  document.addEventListener("click", close);
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") close(); });
  var rename = list.querySelector("[data-focus-title]");
  var titleInput = document.getElementById("doc-title");
  if (rename && titleInput) {
    rename.addEventListener("click", function (event) {
      event.stopPropagation(); close(); titleInput.focus(); titleInput.select();
    });
  }
  var deleteButton = list.querySelector("[data-delete-url]");
  var modal = document.getElementById("delete-modal");
  var form = document.getElementById("delete-form");
  var nameEl = document.getElementById("delete-name");
  if (deleteButton && modal && form) {
    deleteButton.addEventListener("click", function (event) {
      event.stopPropagation(); close();
      form.setAttribute("action", deleteButton.dataset.deleteUrl);
      if (nameEl) nameEl.textContent = deleteButton.dataset.docTitle || "This document";
      modal.hidden = false;
    });
    document.querySelectorAll("[data-close-delete]").forEach(function (b) {
      b.addEventListener("click", function () { modal.hidden = true; });
    });
    modal.addEventListener("click", function (event) { if (event.target === modal) modal.hidden = true; });
  }
})();
