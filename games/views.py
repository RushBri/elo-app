from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect,get_object_or_404
from .forms import MatchForm
from .models import Category,Match,Game,GameRating, CategoryRating
from django.views.decorators.http import require_POST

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