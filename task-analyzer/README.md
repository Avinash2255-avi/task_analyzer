# Smart Task Analyzer

This project implements the **Smart Task Analyzer** assignment in Python (Django) with a small HTML/CSS/JavaScript frontend.

The goal is to help a user decide *what to work on first* by scoring and prioritising tasks based on urgency, importance, effort and dependencies.

---

## 1. Tech Stack

- Python 3.8+
- Django 4.x
- SQLite (default)
- Frontend: HTML5, CSS3, Vanilla JavaScript

---

## 2. Project Structure

```text
task-analyzer/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── task_analyzer/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── tasks/
│       ├── __init__.py
│       ├── admin.py
│       ├── apps.py
│       ├── migrations/
│       │   └── __init__.py
│       ├── models.py
│       ├── scoring.py
│       ├── serializers.py
│       ├── tests.py
│       ├── urls.py
│       └── views.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
└── README.md
```

---

## 3. How to Run the Backend

1. Open a terminal and navigate to the `backend` folder:

   ```bash
   cd backend
   ```

2. (Recommended) Create and activate a virtual environment:

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Run migrations and start the server:

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. The API will be available at `http://127.0.0.1:8000/`.

---

## 4. How to Use the Frontend

1. Open `frontend/index.html` directly in your browser (or serve it with any static file server).
2. Make sure the Django backend is running on `http://127.0.0.1:8000`.
3. In the **Input Tasks** panel:
   - Add individual tasks via the form **or**
   - Paste a JSON array of task objects into the bulk text area and click **Load Bulk JSON**.
4. Choose a **Sorting Strategy** from the dropdown.
5. Click **Analyze Tasks** – the UI calls `POST /api/tasks/analyze/` and displays scored tasks with explanations and colour-coded priority.
6. Optionally, create some tasks in the Django admin and click **Get Suggestions** to hit `GET /api/tasks/suggest/` and show the top 3 tasks for today.

---

## 5. API Overview

### `POST /api/tasks/analyze/`

**Body (option 1 – recommended):**

```json
{
  "strategy": "smart_balance",
  "tasks": [
    {
      "id": 1,
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": []
    }
  ]
}
```

**Body (option 2 – simple):**

```json
[
  {
    "title": "Fix login bug",
    "due_date": "2025-11-30",
    "estimated_hours": 3,
    "importance": 8,
    "dependencies": []
  }
]
```

If `strategy` is omitted it defaults to `"smart_balance"`.

**Response (simplified):**

```json
{
  "strategy": "smart_balance",
  "tasks": [
    {
      "id": 1,
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": [],
      "score": 172.4,
      "priority": "High",
      "warnings": ["Task is due today."],
      "explanation": "Importance 8 on a 1–10 scale. Estimated effort 3 hour(s). Due today."
    }
  ]
}
```

### `GET /api/tasks/suggest/`

Reads all `Task` records from the database, scores them using the same algorithm and returns the top 3 for today.

Optional query parameter:

- `strategy`: one of `fastest_wins`, `high_impact`, `deadline_driven`, `smart_balance` (default).

---

## 6. Priority Algorithm

The core logic lives in `tasks/scoring.py` and is designed to be:

- **Explainable** – each scored task includes a human-readable explanation string.
- **Configurable** – different strategies change how components are weighted.
- **Robust** – handles missing data, past due dates and circular dependencies.

### 6.1 Components

For each task we compute four numeric components:

1. **Urgency**
   - Based on `days_until_due = (due_date - today).days`.
   - Overdue tasks get a strong boost: `>= 120` plus 2 points per day overdue.
   - Due today or in the next 3 days get high urgency.
   - No due date gets a neutral default value.

2. **Importance**
   - User-provided 1–10 scale (validated and clamped).
   - Converted into a component: `importance_component = importance * 10`.
   - This keeps importance highly influential but still balanced with urgency.

3. **Quick Wins / Effort**
   - Fewer hours = higher quick-win score:
     - ≤ 1 hour → 35 points
     - ≤ 3 hours → 20 points
     - ≤ 6 hours → 10 points
     - Longer work → 0 points
   - This rewards tasks that can be finished quickly.

4. **Dependency Influence**
   - We build a reverse dependency graph and count how many tasks depend on each task.
   - Each dependent task adds 18 points to the component.
   - Tasks that unblock more work rise in priority.

### 6.2 Strategies

All strategies use the same components but with different weights:

- **Fastest Wins**
  - Focusses on unblocking energy by finishing small tasks quickly.
  - `score = q * 3 + i * 1.2 + u * 1.0 + d * 1.0`

- **High Impact**
  - Optimises for business impact first.
  - `score = i * 3.0 + d * 2.0 + u * 1.0 + q * 0.5`

- **Deadline Driven**
  - Ideal for crunch periods; deadlines are dominant.
  - `score = u * 3.0 + i * 1.5 + d * 1.0 + q * 0.5`

- **Smart Balance** (default)
  - Balances urgency, impact, dependencies and effort so the user gets a sensible, mixed list:
  - `score = u * 2.0 + i * 2.0 + d * 1.5 + q * 1.2`

The final numeric score is rounded to 2 decimals and mapped to a priority label:

- `High` for scores ≥ 160
- `Medium` for scores ≥ 90
- `Low` otherwise

This label is used by the frontend for colour coding.

---

## 7. Edge Cases & Critical Thinking

- **Past Due Dates**  
  Overdue tasks receive a very high urgency component plus a warning label. This pushes them towards the top of the list and makes the risk clearly visible.

- **Missing or Invalid Data**  
  The lightweight serializer in `serializers.py`:
  - Defaults importance to 5 if missing or invalid
  - Defaults estimated hours to 1 if missing, invalid or ≤ 0
  - Treats missing/invalid due dates as `None` and assigns neutral urgency
  - Normalises dependencies to a list of integers

- **Circular Dependencies**  
  We build a dependency graph and run a DFS to detect back edges. Any tasks involved in cycles are marked with a warning: *"Task is part of a circular dependency chain."*  
  The score is still computed, but the warning signals that human judgement is required.

- **Configurable Priorities**  
  The `strategy` argument lets users pick how to trade off urgency vs importance vs effort. This is passed through from the frontend dropdown to the backend scoring function.

- **Balancing Competing Priorities**  
  The `smart_balance` strategy ensures that no single dimension dominates completely in normal usage. Urgent but low-importance tasks are still visible, but high-impact, blocking tasks with reasonable deadlines will usually float to the top.

---

## 8. Unit Tests

`tasks/tests.py` includes at least three tests focussed on algorithm behaviour:

1. **Overdue vs Future Task** – verifies that, under a deadline-driven strategy, an overdue task scores higher than a future-dated task with the same importance/effort.
2. **High vs Low Importance** – checks that a highly important task outranks a low-importance task under the high-impact strategy.
3. **Fastest Wins Preference** – ensures that under the fastest-wins strategy, a 1‑hour task beats an otherwise similar 8‑hour task.

Run tests with:

```bash
cd backend
python manage.py test
```

---

## 9. Time Breakdown (Example)

- Algorithm design & scoring function: ~60–70 minutes
- Django wiring (models, views, URLs): ~40–50 minutes
- Frontend UI & fetch integration: ~45–60 minutes
- Tests, README and polish: ~30–40 minutes

---

## 10. Future Improvements

With more time I would like to:

- Persist tasks from the frontend into the Django database via dedicated CRUD endpoints instead of only in-memory.
- Add a small learning loop so users can mark suggestions as helpful/not helpful and gradually adjust weights.
- Provide an Eisenhower matrix view (urgent vs important) using the same scores.
- Make weekends/holidays first-class citizens in the urgency calculation.
- Visualise dependency graphs and highlight cycles in the UI.
- Add pagination, filtering and search for large task sets.
