from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="games-home"),
    path("match/new/", views.create_match, name="create-match"),
]