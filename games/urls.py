from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="games-home"),
    path("match/new/", views.create_match, name="create-match"),
    path("matches/pending/", views.pending_matches, name="pending-matches"),
    path("matches/<int:pk>/confirm/", views.confirm_match, name="confirm-match"),
    path("matches/<int:pk>/reject/", views.reject_match, name="reject-match"),
    path("games/<int:pk>/leaderboard/", views.game_leaderboard, name="game-leaderboard"),
    path("categories/<int:pk>/leaderboard/", views.category_leaderboard, name="category-leaderboard"),
    path("players/<str:username>/", views.profile, name="profile"),
   


]