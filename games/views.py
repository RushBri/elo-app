from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect,get_object_or_404
from .forms import MatchForm
from .models import Category,Match,Game,GameRating, CategoryRating,Friendship
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.db.models import Q
from .utils import get_friends
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm

def register(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # log them in right away
            messages.success(request, f"Welcome, {user.username}!")
            return redirect("games-home")
    else:
        form = UserCreationForm()
    return render(request, "games/register.html", {"form": form})

def home(request):
    categories = Category.objects.prefetch_related("games")
    return render(request, "games/home.html", {"categories": categories})

@login_required
def create_match(request):
    if request.method == "POST":
        form = MatchForm(request.POST, user=request.user)
        if form.is_valid():
            match = form.save(commit=False)   # build the object, don't save yet
            match.created_by = request.user
            if form.cleaned_data["result"] == "win":
                match.winner = request.user
            else:
                match.winner = match.opponent
            match.save()
            messages.success(request, "Match submitted! Waiting for your opponent to confirm.")
            return redirect("games-home")
    else:
        form = MatchForm(user=request.user)
    return render(request, "games/create_match.html", {"form": form})




@login_required
def pending_matches(request):
    matches = Match.objects.filter(opponent=request.user, status=Match.PENDING)
    return render(request, "games/pending_matches.html", {"matches": matches})

@login_required
@require_POST
def confirm_match(request, pk):
    match = get_object_or_404(Match, pk=pk, opponent=request.user)
    if match.confirm():
        messages.success(request, "Match confirmed. Ratings updated!")
    else:
        messages.info(request, "That match was already handled.")
    return redirect("pending-matches")

@login_required
@require_POST
def reject_match(request, pk):
    match = get_object_or_404(Match, pk=pk, opponent=request.user, status=Match.PENDING)
    match.status = Match.REJECTED
    match.save()
    messages.info(request, "Match rejected.")
    return redirect("pending-matches")




def game_leaderboard(request, pk):
    game = get_object_or_404(Game, pk=pk)
    ratings = (
        GameRating.objects.filter(game=game)
        .select_related("user") # avoid N+1
        .order_by("-rating")
    )
    return render(request, "games/game_leaderboard.html", {"game": game, "ratings": ratings})



def category_leaderboard(request, pk):
    category = get_object_or_404(Category, pk=pk)
    ratings = (
        CategoryRating.objects.filter(category=category)
        .select_related("user")
        .order_by("-rating")
    )
    return render(request, "games/category_leaderboard.html",
                  {"category": category, "ratings": ratings})



def profile(request, username):
    player = get_object_or_404(User, username=username)

    game_ratings = (
        GameRating.objects.filter(user=player)
        .select_related("game", "game__category")
        .order_by("-rating")
    )
    category_ratings = (
        CategoryRating.objects.filter(user=player)
        .select_related("category")
        .order_by("-rating")
    )

    matches_created = Match.objects.filter(created_by=player)
    matches_received = Match.objects.filter(opponent=player)

    matches = (
        (matches_created | matches_received)
        .filter(status=Match.CONFIRMED)
        .select_related("game", "created_by", "opponent", "winner")
        .order_by("-confirmed_at")[:20]
    )

    return render(request, "games/profile.html", {
        "player": player,
        "game_ratings": game_ratings,
        "category_ratings": category_ratings,
        "matches": matches,
    })


##############


@login_required
def friends(request):
    incoming = Friendship.objects.filter(
        to_user=request.user, accepted=False
    ).select_related("from_user")
    outgoing = Friendship.objects.filter(
        from_user=request.user, accepted=False
    ).select_related("to_user")
    return render(request, "games/friends.html", {
        "friends": get_friends(request.user),
        "incoming": incoming,
        "outgoing": outgoing,
    })

@login_required
@require_POST
def send_friend_request(request):
    username = request.POST.get("username", "").strip()
    try:
        target = User.objects.get(username=username)
    except User.DoesNotExist:
        messages.error(request, "No user with that username.")
        return redirect("friends")

    if target == request.user:
        messages.error(request, "You can't add yourself.")
        return redirect("friends")

    existing = Friendship.objects.filter(
        Q(from_user=request.user, to_user=target) |
        Q(from_user=target, to_user=request.user)
    ).first()

    if existing is None:
        Friendship.objects.create(from_user=request.user, to_user=target)
        messages.success(request, f"Friend request sent to {target.username}.")
    elif existing.accepted:
        messages.info(request, f"You're already friends with {target.username}.")
    elif existing.to_user == request.user:
        # they already asked you, so just accept
        existing.accepted = True
        existing.save()
        messages.success(request, f"You and {target.username} are now friends!")
    else:
        messages.info(request, "You already sent them a request.")
    return redirect("friends")

@login_required
@require_POST
def accept_friend_request(request, pk):
    friendship = get_object_or_404(Friendship, pk=pk, to_user=request.user, accepted=False)
    friendship.accepted = True
    friendship.save()
    messages.success(request, f"You and {friendship.from_user.username} are now friends!")
    return redirect("friends")

@login_required
@require_POST
def remove_friendship(request, pk):
    """Decline a request, cancel one you sent, or unfriend."""
    friendship = get_object_or_404(
        Friendship.objects.filter(Q(from_user=request.user) | Q(to_user=request.user)),
        pk=pk,
    )
    friendship.delete()
    messages.info(request, "Removed.")
    return redirect("friends")