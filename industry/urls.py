from django.urls import include, path

from . import api, views

app_name = "industry"

urlpatterns = [
    path("", views.home, name="home"),
    path("ask/", views.ask, name="ask"),
    path("requests/", views.requests_list, name="requests"),
    path("requests/<int:pk>/answer/", views.answer, name="answer"),
    path("gaps/", views.gaps, name="gaps"),
    path("ai/", views.ai, name="ai"),
    path("questions/", views.questions_page, name="questions"),
    path("questions/<int:pk>/", views.question_page, name="question"),
    path("economy/", views.economy, name="economy"),
    path("economy/<str:code>/", views.economy, name="node"),
    path("professions/", views.professions, name="professions"),
    path("professions/<str:code>/", views.professions, name="profession"),
    path("harvest/", views.harvest_board, name="harvest"),
    path("harvest/pause/", views.harvest_pause, name="harvest-pause"),
    path("harvest/budget/", views.harvest_budget, name="harvest-budget"),
    path("harvest/branch/<str:kind>/<str:code>/", views.harvest_branch, name="harvest-branch"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("api/ping/", api.ping, name="api-ping"),
    path("api/land/", api.land, name="api-land"),
    path("api/harvest/next/", api.harvest_next, name="api-harvest-next"),
    path("api/harvest/heartbeat/", api.harvest_heartbeat, name="api-harvest-heartbeat"),
    path("api/harvest/claim/", api.harvest_claim, name="api-harvest-claim"),
    path("api/harvest/finish/", api.harvest_finish, name="api-harvest-finish"),
    path("api/compute/", api.compute_now, name="api-compute"),
    path("api/harvest/question/next/", api.question_next, name="api-question-next"),
    path("api/harvest/question/<int:pk>/answer/", api.question_answer, name="api-question-answer"),
    path("api/harvest/a360/", api.a360_pull, name="api-a360-pull"),
    path("institutions/", views.institutions, name="institutions"),
    path("institutions/<str:a360_id>/", views.institutions, name="institution"),
    path("api/harvest/budget/", api.harvest_budget, name="api-harvest-budget"),
    path("api/harvest/refresh/", api.harvest_refresh, name="api-harvest-refresh"),
    path("api/", include(api.router.urls)),
]
