from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("check/", views.check, name="check"),
    path("history/", views.history, name="history"),
    path("history/<int:check_id>/", views.history_detail, name="history_detail"),
    path("api/predict/", views.api_predict, name="api_predict"),
    path("api/chat/", views.api_chat, name="api_chat"),
]
