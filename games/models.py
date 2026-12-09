from django.db import models,transaction
from django.contrib.auth.models import User
from django.utils import timezone
from .elo import new_ratings

class Category(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Game(models.Model):
    name = models.CharField(max_length=50)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="games")

    def __str__(self):
        return self.name



class Match(models.Model):
    PENDING, CONFIRMED, REJECTED = "pending", "confirmed", "rejected"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (CONFIRMED, "Confirmed"),
        (REJECTED, "Rejected"),
    ]

    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="matches_created")
    opponent = models.ForeignKey(User, on_delete=models.CASCADE, related_name="matches_received")
    winner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="matches_won")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.game} - {self.created_by} vs {self.opponent} ({self.status})"


    @property
    def loser(self):
        return self.opponent if self.winner == self.created_by else self.created_by

    def confirm(self):
        with transaction.atomic():
            # re-fetch locked so double clicks can't double process
            match = Match.objects.select_for_update().get(pk=self.pk)
            if match.status != Match.PENDING:
                return False

            winner_rating, _ = GameRating.objects.select_for_update().get_or_create(
                user=match.winner, game=match.game
            )
            loser_rating, _ = GameRating.objects.select_for_update().get_or_create(
                user=match.loser, game=match.game
            )

            new_w, new_l = new_ratings(winner_rating.rating, loser_rating.rating)
            winner_rating.rating = new_w
            winner_rating.wins += 1
            loser_rating.rating = new_l
            loser_rating.losses += 1
            winner_rating.save()
            loser_rating.save()

            match.status = Match.CONFIRMED
            match.confirmed_at = timezone.now()
            match.save()
            self.status = match.status
            return True



class GameRating(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    game = models.ForeignKey(Game, on_delete=models.CASCADE)
    rating = models.IntegerField(default=1000)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    


    class Meta:
        unique_together = ("user", "game")

    def __str__(self):
        return f"{self.user} - {self.game}: {self.rating}|W: {self.wins} L: {self.losses}"