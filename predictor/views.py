import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .chat import ask_buddy
from .forms import RiskForm
from .ml_model import predict_risk
from .models import ChatMessage, RiskCheck


def get_session_key(request):
    # Every browser gets its own session key (stored in a cookie).
    # We use it to show each visitor only their own history.
    if not request.session.session_key:
        request.session.save()
    return request.session.session_key


def home(request):
    return render(request, "predictor/home.html")


def check(request):
    result = None
    inputs = None
    page_data = None

    if request.method == "POST":
        form = RiskForm(request.POST)
        if form.is_valid():
            inputs = form.cleaned_data
            result = predict_risk(inputs)

            # Save this check in the database.
            saved = RiskCheck.objects.create(
                session_key=get_session_key(request),
                age=inputs["age"],
                male=bool(inputs["gender"]),
                height_cm=inputs["height_cm"],
                weight_kg=inputs["weight_kg"],
                smoke=bool(inputs["smoke"]),
                alco=bool(inputs["alco"]),
                active=bool(inputs["active"]),
                bmi=result["bmi"],
                risk_percent=result["risk_percent"],
                high_risk=result["high_risk"],
                body_age=result["body_age"],
                reasons=result["reasons"],
            )

            # Data the JavaScript file (check.js) needs.
            page_data = {
                "inputs": inputs,
                "risk_percent": result["risk_percent"],
                "check_id": saved.id,
            }
    else:
        form = RiskForm()

    return render(request, "predictor/check.html", {
        "form": form,
        "result": result,
        "inputs": inputs,
        "page_data": page_data,
    })


def history(request):
    checks = RiskCheck.objects.filter(session_key=get_session_key(request))
    return render(request, "predictor/history.html", {"checks": checks})


def history_detail(request, check_id):
    # Only find the check if it belongs to this visitor, otherwise "404 Not Found".
    saved = get_object_or_404(RiskCheck, id=check_id, session_key=get_session_key(request))
    return render(request, "predictor/history_detail.html", {
        "check": saved,
        "result": saved.result(),
        "chat_messages": saved.messages.all(),
    })


@require_POST
def api_predict(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    form = RiskForm(data)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    return JsonResponse(predict_risk(form.cleaned_data))


@require_POST
def api_chat(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    message = str(data.get("message", "")).strip()[:1000]
    if not message:
        return JsonResponse({"error": "Empty message"}, status=400)

    # Load the user's saved check from the database (only their own).
    saved = RiskCheck.objects.filter(
        id=data.get("check_id"), session_key=get_session_key(request)
    ).first()
    if saved is None:
        return JsonResponse({"error": "Please fill the form again."}, status=404)

    # Earlier messages of this chat, from the database.
    history = [{"role": m.role, "text": m.text} for m in saved.messages.all()]

    try:
        reply = ask_buddy(message, history, saved.inputs(), saved.result())
    except Exception as e:
        print("Gemini error:", e)
        return JsonResponse({"error": "Health Buddy is not available right now. Please try again."}, status=502)

    # Save both messages in the database.
    ChatMessage.objects.create(risk_check=saved, role="user", text=message)
    ChatMessage.objects.create(risk_check=saved, role="bot", text=reply)

    return JsonResponse({"reply": reply})
