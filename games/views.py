from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import MatchForm
from .models import Category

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