(() => {
  const form = document.getElementById("registerForm");
  const notice = document.getElementById("notice");
  const submitButton = form.querySelector('button[type="submit"]');

  function notify(message, type = "info") {
    notice.textContent = message;
    notice.className = `notice visible${type === "error" ? " error" : type === "success" ? " success" : ""}`;
  }

  function errorMessage(payload, status) {
    const detail = payload && (payload.message || payload.detail || payload.error || payload.errors);
    if (typeof detail === "string") return detail;
    if (detail && typeof detail === "object") {
      return Object.entries(detail)
        .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`)
        .join(" · ");
    }
    return `Registration failed (${status}).`;
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const fields = new FormData(form);
    submitButton.disabled = true;
    try {
      const response = await fetch("/api/register/", {
        method: "POST",
        headers: { Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify({
          username: fields.get("username"),
          email: fields.get("email"),
          password: fields.get("password")
        })
      });
      const payload = await response.json().catch(() => null);
      if (!response.ok) throw new Error(errorMessage(payload, response.status));
      form.reset();
      notify("Account created. You can now sign in.", "success");
    } catch (error) {
      notify(error.message, "error");
    } finally {
      submitButton.disabled = false;
    }
  });
})();
