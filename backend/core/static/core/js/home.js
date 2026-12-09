    (() => {
      const tokenKey = "anugaman_access_token";
      const state = {
        token: sessionStorage.getItem(tokenKey),
        boardId: "",
        columns: [],
        jobs: [],
        draggedJobId: "",
        resumeObjectUrl: "",
        detailsRequestId: 0
      };
      const byId = (id) => document.getElementById(id);
      const columnColors = [
        "#347b6c",
        "#426d7e",
        "#5d754a",
        "#866734",
        "#a64e51",
        "#586d8c",
        "#596960"
      ];

      class ApiError extends Error {
        constructor(message, status) {
          super(message);
          this.status = status;
        }
      }

      function notify(message, type = "info") {
        const notice = byId("notice");
        notice.textContent = message;
        notice.className = `notice visible${type === "error" ? " error" : type === "success" ? " success" : ""}`;
      }

      function clearNotice() {
        const notice = byId("notice");
        notice.textContent = "";
        notice.className = "notice";
      }

      function messageFrom(payload, status) {
        const detail = payload && (payload.message || payload.detail || payload.error || payload.errors);
        if (typeof detail === "string") return detail;
        if (detail && typeof detail === "object") {
          return Object.entries(detail)
            .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`)
            .join(" · ");
        }
        return `Request failed (${status}).`;
      }

      async function api(path, options = {}) {
        const headers = { Accept: "application/json" };
        if (state.token) headers.Authorization = `Bearer ${state.token}`;
        const isFormData = options.body instanceof FormData;
        if (options.body !== undefined && !isFormData) headers["Content-Type"] = "application/json";
        const response = await fetch(path, {
          method: options.method || "GET",
          headers,
          body: options.body === undefined
            ? undefined
            : isFormData ? options.body : JSON.stringify(options.body)
        });
        const payload = options.responseType === "blob"
          ? null
          : await response.json().catch(() => null);
        if (!response.ok) {
          const errorPayload = options.responseType === "blob"
            ? await response.json().catch(() => null)
            : payload;
          const error = new ApiError(messageFrom(errorPayload, response.status), response.status);
          if (response.status === 401 && state.token && path !== "/api/login/") {
            signOut(false);
            notify("Your session expired. Please sign in again.", "error");
          }
          throw error;
        }
        return options.responseType === "blob" ? response.blob() : payload;
      }

      function signOut(showMessage = true) {
        state.detailsRequestId += 1;
        releaseResumePreview();
        state.token = null;
        state.boardId = "";
        state.columns = [];
        state.jobs = [];
        sessionStorage.removeItem(tokenKey);
        byId("workspace").hidden = true;
        byId("authPanel").hidden = false;
        byId("userBox").hidden = true;
        byId("userBox").open = false;
        byId("logoutButton").hidden = true;
        byId("loginForm").reset();
        if (showMessage) notify("You have signed out.", "success");
      }

      function option(label, value) {
        const item = document.createElement("option");
        item.textContent = label;
        item.value = value;
        return item;
      }

      function addButton(label, className, handler) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = className;
        button.textContent = label;
        button.addEventListener("click", handler);
        return button;
      }

      async function loadWorkspace() {
        clearNotice();
        const user = await api("/api/me/");
        const username = user.username || user.email || "User";
        byId("userName").textContent = username;
        byId("userInitial").textContent = username.trim().charAt(0).toUpperCase();
        byId("profileName").textContent = username;
        byId("profileEmail").textContent = user.email || "";
        byId("profileInitial").textContent = username.trim().charAt(0).toUpperCase();
        byId("userBox").hidden = false;
        byId("logoutButton").hidden = false;
        byId("authPanel").hidden = true;
        byId("workspace").hidden = false;
        const results = await Promise.allSettled([loadBoards(), loadAnalytics()]);
        const failed = results.find((result) => result.status === "rejected");
        if (failed) notify(failed.reason.message, "error");
      }

      async function loadBoards() {
        const boards = await api("/api/boards/");
        const selector = byId("boardSelect");
        selector.replaceChildren();
        if (!boards.length) {
          selector.append(option("No boards found", ""));
          state.boardId = "";
          state.columns = [];
          state.jobs = [];
          byId("boardName").textContent = "No board yet";
          byId("boardMeta").textContent = "Your account has no boards.";
          populateColumnSelectors();
          renderBoard([]);
          return;
        }
        boards.forEach((board) => selector.append(option(board.name, board.id)));
        const selected = boards.some((board) => board.id === state.boardId)
          ? state.boardId
          : boards[0].id;
        selector.value = selected;
        state.boardId = selected;
        await loadSelectedBoard();
      }

      async function loadSelectedBoard() {
        state.boardId = byId("boardSelect").value;
        if (!state.boardId) {
          state.columns = [];
          state.jobs = [];
          renderBoard([]);
          return;
        }
        const [board, columns] = await Promise.all([
          api(`/api/boards/${encodeURIComponent(state.boardId)}/`),
          api(`/api/boards/${encodeURIComponent(state.boardId)}/columns/`)
        ]);
        state.columns = columns;
        byId("boardName").textContent = board.name;
        byId("boardMeta").textContent = `${columns.length} stages · Drag an application to move it`;
        populateColumnSelectors();
        await loadJobs();
      }

      function populateColumnSelectors() {
        const create = byId("createColumn");
        const move = byId("moveColumn");
        const filter = byId("statusFilter");
        const previousFilter = filter.value;
        create.replaceChildren();
        move.replaceChildren();
        filter.replaceChildren(option("All statuses", ""));
        state.columns.forEach((column) => {
          create.append(option(column.name, column.id));
          move.append(option(column.name, column.id));
          filter.append(option(column.name, column.name.toLowerCase()));
        });
        if (Array.from(filter.options).some((item) => item.value === previousFilter)) {
          filter.value = previousFilter;
        }
        byId("addJobButton").disabled = state.columns.length === 0;
      }

      async function loadJobs() {
        const jobs = [];
        const limit = 100;
        let page = 1;
        let pages = 1;
        do {
          const params = new URLSearchParams({ page: String(page), limit: String(limit) });
          const result = await api(`/api/jobs/?${params.toString()}`);
          jobs.push(...result.jobs);
          pages = Math.max(1, Number(result.pagination.pages) || 1);
          page = Number(result.pagination.page) || page;
          page += 1;
        } while (page <= pages);

        state.jobs = jobs.filter((job) => job.board_id === state.boardId);
        renderFilteredBoard();
      }

      function renderFilteredBoard() {
        const search = byId("searchInput").value.trim().toLocaleLowerCase();
        const status = byId("statusFilter").value;
        const visibleJobs = state.jobs.filter((job) => {
          const matchesSearch = !search || `${job.title} ${job.company}`.toLocaleLowerCase().includes(search);
          return matchesSearch && (!status || job.status === status);
        });
        renderBoard(visibleJobs);
        const countLabel = visibleJobs.length === 1 ? "application" : "applications";
        const total = state.jobs.length;
        const filtered = visibleJobs.length !== total || search || status;
        byId("boardMeta").textContent = `${visibleJobs.length}${filtered ? ` of ${total}` : ""} ${countLabel} · Drag to move between stages`;
      }

      function renderBoard(jobs) {
        const board = byId("kanbanBoard");
        board.replaceChildren();
        if (!state.columns.length) {
          const empty = document.createElement("div");
          empty.className = "empty-board";
          empty.innerHTML = "<div><strong>No stages yet</strong>Create a board with columns to start tracking applications.</div>";
          board.append(empty);
          return;
        }

        state.columns.forEach((column, index) => {
          const section = document.createElement("section");
          section.className = "kanban-column";
          section.style.setProperty("--column-color", columnColors[index % columnColors.length]);
          section.dataset.columnId = column.id;

          const header = document.createElement("header");
          header.className = "column-header";
          const heading = document.createElement("div");
          heading.className = "column-heading";
          const dot = document.createElement("span");
          dot.className = "column-dot";
          dot.setAttribute("aria-hidden", "true");
          dot.textContent = "●";
          const title = document.createElement("span");
          title.textContent = column.name;
          const count = document.createElement("span");
          count.className = "column-count";
          count.textContent = String(jobs.filter((job) => job.column_id === column.id).length);
          count.setAttribute("aria-label", `${count.textContent} applications`);
          heading.append(dot, title);
          header.append(heading, count);

          const cards = document.createElement("div");
          cards.className = "column-cards";
          cards.setAttribute("aria-label", `${column.name} applications`);
          const columnJobs = jobs
            .filter((job) => job.column_id === column.id)
            .sort((left, right) => Number(left.order || 0) - Number(right.order || 0));
          if (columnJobs.length) {
            columnJobs.forEach((job) => cards.append(createJobCard(job)));
          } else {
            const empty = document.createElement("div");
            empty.className = "column-empty";
            empty.textContent = "Drop applications here";
            cards.append(empty);
          }

          const add = addButton("+ Add job", "add-job", () => openCreate(column.id));
          add.setAttribute("aria-label", `Add job to ${column.name}`);
          section.addEventListener("dragover", (event) => {
            event.preventDefault();
            section.classList.add("drag-over");
          });
          section.addEventListener("dragleave", (event) => {
            if (!section.contains(event.relatedTarget)) section.classList.remove("drag-over");
          });
          section.addEventListener("drop", (event) => {
            event.preventDefault();
            section.classList.remove("drag-over");
            const jobId = event.dataTransfer?.getData("text/plain") || state.draggedJobId;
            if (jobId) moveJobToColumn(jobId, column.id);
          });
          section.append(header, cards, add);
          board.append(section);
        });
      }

      function createJobCard(job) {
        const card = document.createElement("article");
        card.className = "job-card";
        card.draggable = true;
        card.tabIndex = 0;
        card.dataset.jobId = job._id;
        card.setAttribute("aria-label", `View details for ${job.title} at ${job.company}.`);

        const title = document.createElement("h3");
        title.textContent = job.title;
        const company = document.createElement("p");
        company.textContent = job.company;
        card.append(title, company);

        if (job.location) {
          const location = document.createElement("span");
          location.className = "job-tag";
          location.textContent = job.location;
          card.append(location);
        }
        if (job.description) {
          const description = document.createElement("p");
          description.className = "job-description";
          description.textContent = job.description;
          card.append(description);
        }
        if (job.salary) {
          const salary = document.createElement("p");
          salary.textContent = `Salary: ${job.salary}`;
          card.append(salary);
        }
        if (job.has_resume) {
          const resumeBadge = document.createElement("span");
          resumeBadge.className = "job-resume-badge";
          resumeBadge.textContent = "Resume attached";
          card.append(resumeBadge);
        }

        const menu = document.createElement("details");
        menu.className = "card-menu";
        const summary = document.createElement("summary");
        summary.textContent = "⋮";
        summary.setAttribute("aria-label", `Actions for ${job.title}`);
        const actions = document.createElement("div");
        actions.className = "card-menu-items";
        const menuAction = (label, handler, className = "") => {
          const button = addButton(label, className, () => {
            menu.open = false;
            handler();
          });
          actions.append(button);
        };
        menuAction("Details", () => showDetails(job._id));
        menuAction("Edit", () => openEdit(job));
        menuAction("Move", () => openMove(job));
        menuAction("Delete", () => removeJob(job._id), "danger");
        menu.append(summary, actions);
        card.append(menu);

        card.addEventListener("click", (event) => {
          if (event.target instanceof Element && event.target.closest(".card-menu")) return;
          showDetails(job._id);
        });
        card.addEventListener("keydown", (event) => {
          if (event.target !== card || (event.key !== "Enter" && event.key !== " ")) return;
          event.preventDefault();
          showDetails(job._id);
        });
        card.addEventListener("dragstart", (event) => {
          state.draggedJobId = job._id;
          card.classList.add("dragging");
          if (event.dataTransfer) {
            event.dataTransfer.effectAllowed = "move";
            event.dataTransfer.setData("text/plain", job._id);
          }
        });
        card.addEventListener("dragend", () => {
          state.draggedJobId = "";
          card.classList.remove("dragging");
          document.querySelectorAll(".kanban-column.drag-over").forEach((column) => column.classList.remove("drag-over"));
        });
        return card;
      }

      function openCreate(columnId) {
        if (!state.columns.length) {
          notify("Create a board column before adding an application.", "error");
          return;
        }
        byId("createJobForm").reset();
        byId("createColumn").value = columnId || state.columns[0].id;
        byId("createDialog").showModal();
      }

      async function moveJobToColumn(jobId, targetColumnId) {
        const job = state.jobs.find((item) => item._id === jobId);
        if (!job || job.column_id === targetColumnId) return;
        const nextOrder = state.jobs
          .filter((item) => item.column_id === targetColumnId)
          .reduce((maximum, item) => Math.max(maximum, Number(item.order) || 0), 0) + 100;
        try {
          await api(`/api/jobs/${encodeURIComponent(jobId)}/move/`, {
            method: "PATCH",
            body: { target_column_id: targetColumnId, new_order: nextOrder }
          });
          await refreshWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      }

      function showEmpty(container, message) {
        const item = document.createElement("li");
        item.className = "subtle";
        item.textContent = message;
        container.replaceChildren(item);
      }

      function renderOverviewList(list, entries, emptyMessage) {
        list.replaceChildren();
        if (!entries.length) {
          showEmpty(list, emptyMessage);
          return;
        }
        entries.forEach(([label, value]) => {
          const item = document.createElement("li");
          const name = document.createElement("span");
          const count = document.createElement("strong");
          name.textContent = label || "Uncategorized";
          count.textContent = value;
          item.append(name, count);
          list.append(item);
        });
      }

      async function loadAnalytics() {
        const [summary, distribution, recent] = await Promise.all([
          api("/api/analytics/summary/"),
          api("/api/analytics/status-distribution/"),
          api("/api/analytics/recent-applications/")
        ]);
        byId("totalJobs").textContent = summary.total_jobs;
        byId("interviewingJobs").textContent = summary.interviewing;
        byId("offerJobs").textContent = summary.offers;
        byId("rejectedJobs").textContent = summary.rejected;
        renderOverviewList(byId("distributionList"), distribution.map((item) => [item.status, item.count]), "No status data yet.");
        renderOverviewList(byId("recentList"), recent.map((item) => [`${item.title} · ${item.company}`, item.status]), "No applications yet.");
      }

      function releaseResumePreview() {
        if (state.resumeObjectUrl) URL.revokeObjectURL(state.resumeObjectUrl);
        state.resumeObjectUrl = "";
        byId("resumePreview").removeAttribute("src");
        byId("resumePreview").hidden = true;
        byId("resumeOpenLink").removeAttribute("href");
        byId("resumeOpenLink").hidden = true;
      }

      async function showDetails(jobId) {
        const requestId = ++state.detailsRequestId;
        releaseResumePreview();
        try {
          const job = await api(`/api/jobs/${encodeURIComponent(jobId)}/`);
          if (requestId !== state.detailsRequestId) return;

          byId("detailsHeading").textContent = `${job.title} at ${job.company}`;
          const content = byId("detailsContent");
          content.replaceChildren();
          [
            ["Company", job.company],
            ["Location", job.location],
            ["Salary", job.salary],
            ["Status", job.status],
            ["Description", job.description]
          ].forEach(([label, value]) => {
            if (!value) return;
            const item = document.createElement("div");
            item.className = "job-detail-item";
            if (label === "Description") item.classList.add("job-detail-item--wide");
            const term = document.createElement("dt");
            term.textContent = label;
            const description = document.createElement("dd");
            description.textContent = value;
            item.append(term, description);
            content.append(item);
          });
          byId("resumeSection").hidden = !job.has_resume;
          byId("detailsDialog").showModal();
          if (job.has_resume) {
            const resume = await api(
              `/api/jobs/${encodeURIComponent(jobId)}/resume/`,
              { responseType: "blob" }
            );
            if (requestId !== state.detailsRequestId) return;
            state.resumeObjectUrl = URL.createObjectURL(resume);
            byId("resumePreview").src = state.resumeObjectUrl;
            byId("resumePreview").hidden = false;
            byId("resumeOpenLink").href = state.resumeObjectUrl;
            byId("resumeOpenLink").hidden = false;
          }
        } catch (error) {
          notify(error.message, "error");
        }
      }

      function openEdit(job) {
        const form = byId("editJobForm");
        form.elements.job_id.value = job._id;
        form.elements.title.value = job.title || "";
        form.elements.company.value = job.company || "";
        form.elements.location.value = job.location || "";
        form.elements.salary.value = job.salary ?? "";
        form.elements.description.value = job.description || "";
        form.elements.resume.value = "";
        form.elements.remove_resume.checked = false;
        byId("editResumeStatus").textContent = job.has_resume
          ? "A resume is attached. Choose a PDF to replace it."
          : "No resume is attached. You can optionally add one.";
        byId("removeResumeOption").hidden = !job.has_resume;
        byId("editDialog").showModal();
      }

      function openMove(job) {
        if (!state.columns.length) {
          notify("This board has no columns to move the application into.", "error");
          return;
        }
        const form = byId("moveJobForm");
        form.elements.job_id.value = job._id;
        form.elements.target_column_id.value = state.columns.find((column) => column.id === job.column_id)?.id || state.columns[0].id;
        form.elements.new_order.value = Number(job.order || 0) + 100;
        byId("moveDialog").showModal();
      }

      async function removeJob(jobId) {
        if (!window.confirm("Delete this application? This cannot be undone.")) return;
        try {
          await api(`/api/jobs/${encodeURIComponent(jobId)}/`, { method: "DELETE" });
          notify("Application deleted.", "success");
          await refreshWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      }

      async function refreshWorkspace() {
        const results = await Promise.allSettled([loadSelectedBoard(), loadAnalytics()]);
        const failed = results.find((result) => result.status === "rejected");
        if (failed) notify(failed.reason.message, "error");
      }

      byId("loginForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        try {
          const result = await api("/api/login/", {
            method: "POST",
            body: { email: form.get("email"), password: form.get("password") }
          });
          state.token = result.access_token;
          sessionStorage.setItem(tokenKey, state.token);
          await loadWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      });

      byId("boardSelect").addEventListener("change", async () => {
        try {
          await loadSelectedBoard();
        } catch (error) {
          notify(error.message, "error");
        }
      });

      byId("createJobForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const formElement = event.currentTarget;
        const form = new FormData(formElement);
        const body = new FormData();
        ["title", "company", "column_id"].forEach((name) => {
          body.append(name, form.get(name));
        });
        ["location", "salary", "description"].forEach((name) => {
          const value = form.get(name);
          if (value) body.append(name, value);
        });
        const resume = form.get("resume");
        if (resume && resume.size > 0) body.append("resume", resume);
        try {
          await api("/api/jobs/", {
            method: "POST",
            body
          });
          byId("createDialog").close();
          formElement.reset();
          notify("Application added.", "success");
          await refreshWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      });

      byId("editJobForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const formElement = event.currentTarget;
        const form = new FormData(formElement);
        const body = new FormData();
        ["title", "company", "location", "salary", "description"].forEach((name) => {
          body.append(name, form.get(name));
        });
        const resume = form.get("resume");
        if (resume && resume.size > 0) body.append("resume", resume);
        if (form.get("remove_resume")) body.append("remove_resume", "true");
        const jobId = form.get("job_id");
        try {
          await api(`/api/jobs/${encodeURIComponent(jobId)}/`, {
            method: "PATCH",
            body
          });
          byId("editDialog").close();
          formElement.reset();
          notify("Application updated.", "success");
          await refreshWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      });
      byId("editJobForm").elements.resume.addEventListener("change", (event) => {
        if (event.currentTarget.files.length) {
          byId("editJobForm").elements.remove_resume.checked = false;
        }
      });

      byId("moveJobForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const jobId = form.get("job_id");
        try {
          await api(`/api/jobs/${encodeURIComponent(jobId)}/move/`, {
            method: "PATCH",
            body: {
              target_column_id: form.get("target_column_id"),
              new_order: Number(form.get("new_order"))
            }
          });
          byId("moveDialog").close();
          notify("Application moved.", "success");
          await refreshWorkspace();
        } catch (error) {
          notify(error.message, "error");
        }
      });

      byId("filterForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        renderFilteredBoard();
      });

      byId("statusFilter").addEventListener("change", renderFilteredBoard);

      byId("addJobButton").addEventListener("click", () => openCreate());
      byId("refreshButton").addEventListener("click", refreshWorkspace);
      byId("logoutButton").addEventListener("click", () => signOut());
      document.addEventListener("click", (event) => {
        const profileMenu = byId("userBox");
        if (profileMenu.open && !profileMenu.contains(event.target)) {
          profileMenu.open = false;
        }
      });
      byId("cancelCreate").addEventListener("click", () => byId("createDialog").close());
      byId("cancelEdit").addEventListener("click", () => byId("editDialog").close());
      byId("cancelMove").addEventListener("click", () => byId("moveDialog").close());
      byId("closeDetails").addEventListener("click", () => byId("detailsDialog").close());
      byId("detailsDialog").addEventListener("close", () => {
        state.detailsRequestId += 1;
        releaseResumePreview();
      });

      if (state.token) {
        loadWorkspace().catch((error) => {
          if (error.status !== 401) notify(error.message, "error");
        });
      }
    })();
