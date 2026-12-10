from django.urls import include, path

from . import api, views

app_name = "industry"

urlpatterns = [
    path("", views.home, name="home"),
    path("ask/", views.ask, name="ask"),
    path("requests/", views.requests_list, name="requests"),
    path("requests/<int:pk>/answer/", views.answer, name="answer"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("api/ping/", api.ping, name="api-ping"),
    path("api/land/", api.land, name="api-land"),
    path("api/", include(api.router.urls)),
]
