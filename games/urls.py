from django.urls import path
from . import views
from django.contrib.auth import views as auth_views


urlpatterns = [
    path("", views.home, name="games-home"),
    path("match/new/", views.create_match, name="create-match"),
    path("matches/pending/", views.pending_matches, name="pending-matches"),
    path("matches/<int:pk>/confirm/", views.confirm_match, name="confirm-match"),
    path("matches/<int:pk>/reject/", views.reject_match, name="reject-match"),
    path("games/<int:pk>/leaderboard/", views.game_leaderboard, name="game-leaderboard"),
    path("categories/<int:pk>/leaderboard/", views.category_leaderboard, name="category-leaderboard"),
    path("players/<str:username>/", views.profile, name="profile"),
    path("friends/", views.friends, name="friends"),
    path("friends/add/", views.send_friend_request, name="send-friend-request"),
    path("friends/<int:pk>/accept/", views.accept_friend_request, name="accept-friend-request"),
    path("friends/<int:pk>/remove/", views.remove_friendship, name="remove-friendship"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(template_name="games/login.html"), name="login"),
   


]