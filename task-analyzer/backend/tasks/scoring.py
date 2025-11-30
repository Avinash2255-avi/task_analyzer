from datetime import date
from typing import Dict, List, Any, Set
from .serializers import normalise_task

def _build_dependents(tasks: Dict[int, dict]) -> Dict[int, int]:
    dependents_count = {task_id: 0 for task_id in tasks.keys()}
    for t in tasks.values():
        for dep in t.get("dependencies", []):
            if dep in dependents_count:
                dependents_count[dep] += 1
    return dependents_count

def _detect_cycles(tasks: Dict[int, dict]) -> Set[int]:
    graph = {tid: t.get("dependencies", []) for tid, t in tasks.items()}
    visited = set()
    stack = set()
    cyclic = set()

    def dfs(node):
        if node in stack:
            cyclic.update(stack)
            return
        if node in visited:
            return
        visited.add(node)
        stack.add(node)
        for nb in graph.get(node, []):
            if nb in tasks:  # ignore missing refs
                dfs(nb)
        stack.remove(node)

    for node in graph.keys():
        if node not in visited:
            dfs(node)
    return cyclic

def _priority_label(score: float) -> str:
    if score >= 160:
        return "High"
    if score >= 90:
        return "Medium"
    return "Low"

def _calculate_components(task: dict, today: date, dependents_count: Dict[int, int]):
    t_id = task["id"]
    due = task.get("due_date")
    importance = task.get("importance", 5)
    est_hours = task.get("estimated_hours", 1)
    dependents = dependents_count.get(t_id, 0)

    # Urgency
    if due is None:
        days_until_due = None
        urgency = 20  # neutral default
    else:
        days_until_due = (due - today).days
        if days_until_due < 0:
            urgency = 120 + abs(days_until_due) * 2  # clearly overdue
        elif days_until_due <= 1:
            urgency = 90
        elif days_until_due <= 3:
            urgency = 70
        elif days_until_due <= 7:
            urgency = 50
        else:
            urgency = max(10, 40 - min(days_until_due, 30))
    
    importance_component = importance * 10

    
    if est_hours <= 1:
        quick_wins = 35
    elif est_hours <= 3:
        quick_wins = 20
    elif est_hours <= 6:
        quick_wins = 10
    else:
        quick_wins = 0

    # Dependency influence: tasks that unblock more work get a boost
    dependency_influence = dependents * 18

    return {
        "urgency": urgency,
        "importance": importance_component,
        "quick_wins": quick_wins,
        "dependency_influence": dependency_influence,
    }

def _combine_score(components: dict, strategy: str) -> float:
    u = components["urgency"]
    i = components["importance"]
    q = components["quick_wins"]
    d = components["dependency_influence"]

    strategy = (strategy or "smart_balance").lower()

    if strategy == "fastest_wins":
        return q * 3 + i * 1.2 + u * 1.0 + d * 1.0
    if strategy == "high_impact":
        return i * 3.0 + d * 2.0 + u * 1.0 + q * 0.5
    if strategy == "deadline_driven":
        return u * 3.0 + i * 1.5 + d * 1.0 + q * 0.5
    # smart_balance
    return u * 2.0 + i * 2.0 + d * 1.5 + q * 1.2

def analyze_tasks(raw_tasks: List[dict], strategy: str = "smart_balance") -> List[dict]:
    """High-level helper used by the views.

    1. Normalises input
    2. Detects cycles & dependents
    3. Calculates scores + explanations
    4. Returns a sorted list (highest score first)
    """
    if raw_tasks is None:
        raw_tasks = []

    # Step 1: normalise & attach ids
    tasks_map: Dict[int, dict] = {}
    for idx, raw in enumerate(raw_tasks, start=1):
        t = normalise_task(raw, idx)
        tasks_map[t["id"]] = t

    today = date.today()

    # Step 2: dependency analysis
    dependents_count = _build_dependents(tasks_map)
    cyclic_ids = _detect_cycles(tasks_map)

    # Step 3: scoring
    enriched: List[dict] = []
    for t_id, task in tasks_map.items():
        components = _calculate_components(task, today, dependents_count)
        score = _combine_score(components, strategy)
        label = _priority_label(score)

        warnings = []
        if task.get("due_date") is None:
            warnings.append("Missing due date – treated as neutral urgency.")
        else:
            days_until_due = (task["due_date"] - today).days
            if days_until_due < 0:
                warnings.append("Task is past due.")
            elif days_until_due == 0:
                warnings.append("Task is due today.")

        if t_id in cyclic_ids:
            warnings.append("Task is part of a circular dependency chain.")

        if dependents_count.get(t_id, 0) > 0:
            warnings.append(
                f"This task unblocks {dependents_count[t_id]} other task(s)."
            )

        explanation_bits = []
        explanation_bits.append(f"Importance {task['importance']} on a 1–10 scale.")
        explanation_bits.append(f"Estimated effort {task['estimated_hours']} hour(s).")
        if task.get("due_date"):
            d = (task["due_date"] - today).days
            if d < 0:
                explanation_bits.append(f"Due {-d} day(s) ago (overdue).")
            elif d == 0:
                explanation_bits.append("Due today.")
            else:
                explanation_bits.append(f"Due in {d} day(s).")
        else:
            explanation_bits.append("No due date provided.")

        if dependents_count.get(t_id, 0) > 0:
            explanation_bits.append(
                f"Blocks {dependents_count[t_id]} other task(s)."
            )

        explanation = " ".join(explanation_bits)

        enriched.append({
            **task,
            "score": round(score, 2),
            "priority": label,
            "warnings": warnings,
            "explanation": explanation,
        })

    # Step 4: sort by score (desc), then by due date, then by importance
    def sort_key(t):
        due = t.get("due_date")
        # None due dates are treated as far future
        due_val = due.toordinal() if due is not None else 10**9
        return (-t["score"], due_val, -t["importance"])

    enriched.sort(key=sort_key)
    return enriched

def top_suggestions_for_today(raw_tasks: List[dict], strategy: str = "smart_balance", limit: int = 3):
    analyzed = analyze_tasks(raw_tasks, strategy=strategy)
    return analyzed[:limit]
