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


    def _apply_result(self, model, **target):
        """Update winner/loser rows on a rating model (GameRating or CategoryRating)."""
        w, _ = model.objects.select_for_update().get_or_create(user=self.winner, **target)
        l, _ = model.objects.select_for_update().get_or_create(user=self.loser, **target)
        w.rating, l.rating = new_ratings(w.rating, l.rating)
        w.wins += 1
        l.losses += 1
        w.save()
        l.save()

    def confirm(self):
        with transaction.atomic():
            match = Match.objects.select_for_update().get(pk=self.pk)
            if match.status != Match.PENDING:
                return False

            match._apply_result(GameRating, game=match.game)
            match._apply_result(CategoryRating, category=match.game.category)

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



class CategoryRating(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    rating = models.IntegerField(default=1000)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)

    class Meta:
        unique_together = ("user","category")


    def __str__(self):
        return f"{self.user} - {self.category}: {self.rating}|W: {self.wins} L: {self.losses}"


class Friendship(models.Model):
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="friend_requests_sent")
    to_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="friend_requests_received")
    accepted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["from_user", "to_user"], name="unique_friend_request"),
        ]

    def __str__(self):
        status = "friends" if self.accepted else "pending"
        return f"{self.from_user} -> {self.to_user} ({status})"