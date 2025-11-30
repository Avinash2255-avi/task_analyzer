const tasks = [];

function renderLocalTasks() {
    const container = document.getElementById("localTasks");
    if (!tasks.length) {
        container.innerHTML = "<p class='hint'>No tasks added yet.</p>";
        return;
    }
    const pills = tasks.map((t, idx) => {
        return `<span class="task-pill">#${idx + 1}: ${t.title}</span>`;
    });
    container.innerHTML = `<p class="hint">Local task list (not yet scored):</p>${pills.join("")}`;
}

function parseDependencies(raw) {
    if (!raw) return [];
    return raw.split(",").map(s => s.trim()).filter(Boolean).map(Number).filter(n => !Number.isNaN(n));
}

document.getElementById("taskForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const title = document.getElementById("title").value.trim();
    const due_date = document.getElementById("due_date").value || null;
    const estimated_hours = parseInt(document.getElementById("estimated_hours").value || "1", 10);
    const importance = parseInt(document.getElementById("importance").value || "5", 10);
    const dependencies = parseDependencies(document.getElementById("dependencies").value);

    if (!title) {
        alert("Title is required");
        return;
    }

    tasks.push({
        id: tasks.length + 1,
        title,
        due_date,
        estimated_hours,
        importance,
        dependencies,
    });

    (e.target).reset();
    renderLocalTasks();
});

document.getElementById("loadBulk").addEventListener("click", () => {
    const text = document.getElementById("bulkInput").value.trim();
    if (!text) {
        alert("Paste a JSON array first.");
        return;
    }
    try {
        const arr = JSON.parse(text);
        if (!Array.isArray(arr)) {
            alert("Bulk input must be a JSON array of tasks.");
            return;
        }
        arr.forEach(obj => {
            tasks.push({
                id: tasks.length + 1,
                title: obj.title || `Task ${tasks.length + 1}`,
                due_date: obj.due_date || null,
                estimated_hours: obj.estimated_hours ?? 1,
                importance: obj.importance ?? 5,
                dependencies: Array.isArray(obj.dependencies) ? obj.dependencies : [],
            });
        });
        renderLocalTasks();
    } catch (err) {
        console.error(err);
        alert("Invalid JSON. Please check your input.");
    }
});

document.getElementById("clearTasks").addEventListener("click", () => {
    tasks.length = 0;
    renderLocalTasks();
});

async function analyzeTasks() {
    const status = document.getElementById("status");
    const results = document.getElementById("results");
    const strategy = document.getElementById("strategy").value;

    if (!tasks.length) {
        alert("Add at least one task before analyzing.");
        return;
    }

    status.textContent = "Analyzing tasks...";
    results.innerHTML = "";

    try {
        const response = await fetch("http://127.0.0.1:8000/api/tasks/analyze/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                strategy,
                tasks,
            }),
        });

        if (!response.ok) {
            const text = await response.text();
            throw new Error(text || "Request failed");
        }

        const data = await response.json();
        const analyzed = Array.isArray(data.tasks) ? data.tasks : data;
        status.textContent = `Strategy: ${strategy.replace("_", " ")} | ${analyzed.length} task(s) scored.`;
        renderResults(analyzed, results);
    } catch (err) {
        console.error(err);
        status.textContent = "";
        alert("Failed to analyze tasks. Check that your backend is running on http://127.0.0.1:8000");
    }
}

function renderResults(tasksWithScores, container) {
    if (!tasksWithScores.length) {
        container.innerHTML = "<p class='hint'>No results.</p>";
        return;
    }
    container.innerHTML = tasksWithScores.map(t => {
        const priorityClass = t.priority === "High"
            ? "priority-high"
            : t.priority === "Medium"
            ? "priority-medium"
            : "priority-low";

        const deps = (t.dependencies && t.dependencies.length)
            ? `Depends on: [${t.dependencies.join(", ")}]`
            : "No dependencies";

        const warnings = (t.warnings && t.warnings.length)
            ? `<div class="warnings">Warnings: ${t.warnings.join(" | ")}</div>`
            : "";

        return `
            <article class="task-card">
                <div class="task-header">
                    <div class="task-title">${t.title}</div>
                    <div class="priority-tag ${priorityClass}">${t.priority}</div>
                </div>
                <div class="task-meta">
                    <span>Score: <strong>${t.score}</strong></span>
                    <span>Due: ${t.due_date || "N/A"}</span>
                    <span>Hours: ${t.estimated_hours}</span>
                    <span>Importance: ${t.importance}</span>
                    <span>${deps}</span>
                </div>
                <div class="task-explanation">${t.explanation}</div>
                ${warnings}
            </article>
        `;
    }).join("");
}

async function fetchSuggestions() {
    const container = document.getElementById("suggestions");
    container.innerHTML = "<p class='hint'>Loading suggestions...</p>";
    const strategy = document.getElementById("strategy").value;

    try {
        const response = await fetch(`http://127.0.0.1:8000/api/tasks/suggest/?strategy=${encodeURIComponent(strategy)}`);
        if (!response.ok) {
            const text = await response.text();
            throw new Error(text || "Request failed");
        }
        const data = await response.json();
        const suggestions = Array.isArray(data.tasks) ? data.tasks : data;
        container.innerHTML = "";
        renderResults(suggestions, container);
    } catch (err) {
        console.error(err);
        container.innerHTML = "<p class='hint'>Failed to load suggestions. Check that your backend is running.</p>";
    }
}

document.getElementById("analyzeBtn").addEventListener("click", analyzeTasks);
document.getElementById("suggestBtn").addEventListener("click", fetchSuggestions);

renderLocalTasks();
