import json
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseNotAllowed
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from .scoring import analyze_tasks, top_suggestions_for_today
from .models import Task


def _parse_body(request):
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return None
    return data


@csrf_exempt
def analyze_view(request):
    # Allow CORS preflight (OPTIONS) – browser sends this before POST
    if request.method == "OPTIONS":
        # Empty 200 is enough; django-cors-headers will attach CORS headers
        return JsonResponse({}, status=200)

    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])

    data = _parse_body(request)
    if data is None:
        return HttpResponseBadRequest("Invalid JSON body.")

    strategy = "smart_balance"
    # The client can either send a raw list of tasks OR an object {tasks: [...], strategy: "..."}
    if isinstance(data, list):
        tasks_payload = data
    elif isinstance(data, dict):
        tasks_payload = data.get("tasks", [])
        strategy = data.get("strategy", strategy)
    else:
        return HttpResponseBadRequest("Unsupported JSON format.")

    analyzed = analyze_tasks(tasks_payload, strategy=strategy)
    return JsonResponse({"strategy": strategy, "tasks": analyzed}, safe=False)


@require_GET
def suggest_view(request):
    """
    Return the top 3 suggested tasks for today.

    For simplicity we read from the DB Task model. In the README we explain
    that you can create tasks through the Django admin before calling this
    endpoint, or the UI can be extended to persist tasks.
    """
    strategy = request.GET.get("strategy", "smart_balance")
    raw_tasks = []
    for t in Task.objects.all():
        raw_tasks.append({
            "id": t.id,
            "title": t.title,
            "due_date": t.due_date,
            "importance": t.importance,
            "estimated_hours": t.estimated_hours,
            "dependencies": t.dependencies or [],
        })
    suggestions = top_suggestions_for_today(raw_tasks, strategy=strategy, limit=3)
    return JsonResponse({"strategy": strategy, "tasks": suggestions}, safe=False)
