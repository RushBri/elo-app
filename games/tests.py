from django.test import TestCase

from django.contrib.auth.models import User
from .elo import expected_score, new_ratings
from .forms import MatchForm
from .models import (
    Category, CategoryRating, Friendship, Game, GameRating, Match,
)
from .utils import get_friends

"""
Testing for elo math 
"""
class EloTests(TestCase):
    def test_equal_ratings_expect_fifty_percent(self):
        self.assertEqual(expected_score(1000, 1000), 0.5)

    def test_equal_ratings_move_sixteen_points(self):
        self.assertEqual(new_ratings(1000, 1000), (1016, 984))

    def test_upset_win_gains_more_than_expected_win(self):
        underdog_new, _ = new_ratings(900, 1100)
        favorite_new, _ = new_ratings(1100, 900)
        self.assertGreater(underdog_new - 900, favorite_new - 1100)

    def test_total_rating_is_preserved(self):
        w, l = new_ratings(1234, 1087)
        self.assertAlmostEqual(w + l, 1234 + 1087, delta=1)  # delta=1 allows for rounding


"""
match validation test 
"""
class MatchConfirmTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass12345")
        self.bob = User.objects.create_user("bob", password="pass12345")
        self.category = Category.objects.create(name="Card Games")
        self.game = Game.objects.create(category=self.category, name="Spit")
        self.match = Match.objects.create(
            game=self.game,
            created_by=self.alice,
            opponent=self.bob,
            winner=self.alice,
        )

    def test_confirm_updates_game_ratings(self):
        self.assertTrue(self.match.confirm())
        a = GameRating.objects.get(user=self.alice, game=self.game)
        b = GameRating.objects.get(user=self.bob, game=self.game)
        self.assertEqual((a.rating, a.wins, a.losses), (1016, 1, 0))
        self.assertEqual((b.rating, b.wins, b.losses), (984, 0, 1))

    def test_confirm_updates_category_ratings(self):
        self.match.confirm()
        a = CategoryRating.objects.get(user=self.alice, category=self.category)
        b = CategoryRating.objects.get(user=self.bob, category=self.category)
        self.assertEqual(a.rating, 1016)
        self.assertEqual(b.rating, 984)

    def test_confirm_marks_match_confirmed(self):
        self.match.confirm()
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.CONFIRMED)
        self.assertIsNotNone(self.match.confirmed_at)

    def test_confirming_twice_does_not_double_count(self):
        self.assertTrue(self.match.confirm())
        self.assertFalse(self.match.confirm())  # second call is refused
        a = GameRating.objects.get(user=self.alice, game=self.game)
        self.assertEqual(a.rating, 1016)
        self.assertEqual(a.wins, 1)

    def test_loser_property_when_opponent_wins(self):
        self.match.winner = self.bob
        self.match.save()
        self.assertEqual(self.match.loser, self.alice)

    def test_rejected_match_cannot_be_confirmed(self):
        self.match.status = Match.REJECTED
        self.match.save()
        self.assertFalse(self.match.confirm())
        self.assertFalse(GameRating.objects.exists())



"""
views and permission test 
"""

class MatchViewTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass12345")
        self.bob = User.objects.create_user("bob", password="pass12345")
        self.carol = User.objects.create_user("carol", password="pass12345")
        category = Category.objects.create(name="Card Games")
        self.game = Game.objects.create(category=category, name="Spit")
        self.match = Match.objects.create(
            game=self.game, created_by=self.alice,
            opponent=self.bob, winner=self.alice,
        )

    def test_opponent_can_confirm(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(f"/matches/{self.match.pk}/confirm/")
        self.assertRedirects(response, "/matches/pending/")
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.CONFIRMED)

    def test_creator_cannot_confirm_own_match(self):
        self.client.login(username="alice", password="pass12345")
        response = self.client.post(f"/matches/{self.match.pk}/confirm/")
        self.assertEqual(response.status_code, 404)
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.PENDING)

    def test_stranger_cannot_confirm(self):
        self.client.login(username="carol", password="pass12345")
        response = self.client.post(f"/matches/{self.match.pk}/confirm/")
        self.assertEqual(response.status_code, 404)

    def test_confirm_requires_post(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.get(f"/matches/{self.match.pk}/confirm/")
        self.assertEqual(response.status_code, 405)

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.post(f"/matches/{self.match.pk}/confirm/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_reject_changes_no_ratings(self):
        self.client.login(username="bob", password="pass12345")
        self.client.post(f"/matches/{self.match.pk}/reject/")
        self.match.refresh_from_db()
        self.assertEqual(self.match.status, Match.REJECTED)
        self.assertFalse(GameRating.objects.exists())


"""
friends and create match form test 
"""

class FriendTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass12345")
        self.bob = User.objects.create_user("bob", password="pass12345")
        self.carol = User.objects.create_user("carol", password="pass12345")
        category = Category.objects.create(name="Card Games")
        self.game = Game.objects.create(category=category, name="Spit")

    def test_get_friends_works_in_both_directions(self):
        Friendship.objects.create(from_user=self.alice, to_user=self.bob, accepted=True)
        self.assertIn(self.bob, get_friends(self.alice))
        self.assertIn(self.alice, get_friends(self.bob))

    def test_pending_request_is_not_friendship(self):
        Friendship.objects.create(from_user=self.alice, to_user=self.bob)
        self.assertNotIn(self.bob, get_friends(self.alice))

    def test_send_request_creates_friendship(self):
        self.client.login(username="alice", password="pass12345")
        self.client.post("/friends/add/", {"username": "bob"})
        self.assertTrue(
            Friendship.objects.filter(from_user=self.alice, to_user=self.bob).exists()
        )

    def test_cannot_friend_yourself(self):
        self.client.login(username="alice", password="pass12345")
        self.client.post("/friends/add/", {"username": "alice"})
        self.assertFalse(Friendship.objects.exists())

    def test_requesting_someone_who_requested_you_accepts(self):
        Friendship.objects.create(from_user=self.bob, to_user=self.alice)
        self.client.login(username="alice", password="pass12345")
        self.client.post("/friends/add/", {"username": "bob"})
        self.assertEqual(Friendship.objects.count(), 1)
        self.assertTrue(Friendship.objects.get().accepted)

    def test_only_recipient_can_accept(self):
        f = Friendship.objects.create(from_user=self.alice, to_user=self.bob)
        self.client.login(username="alice", password="pass12345")  # the sender
        response = self.client.post(f"/friends/{f.pk}/accept/")
        self.assertEqual(response.status_code, 404)
        f.refresh_from_db()
        self.assertFalse(f.accepted)

    def test_match_form_rejects_non_friend_opponent(self):
        form = MatchForm(
            data={"game": self.game.pk, "opponent": self.carol.pk, "result": "win"},
            user=self.alice,
        )
        self.assertFalse(form.is_valid())

    def test_match_form_accepts_friend_opponent(self):
        Friendship.objects.create(from_user=self.alice, to_user=self.bob, accepted=True)
        form = MatchForm(
            data={"game": self.game.pk, "opponent": self.bob.pk, "result": "win"},
            user=self.alice,
        )
        self.assertTrue(form.is_valid())

    def test_create_match_sets_winner_from_result(self):
        Friendship.objects.create(from_user=self.alice, to_user=self.bob, accepted=True)
        self.client.login(username="alice", password="pass12345")
        self.client.post("/match/new/", {
            "game": self.game.pk, "opponent": self.bob.pk, "result": "loss",
        })
        match = Match.objects.get()
        self.assertEqual(match.created_by, self.alice)
        self.assertEqual(match.winner, self.bob)
        self.assertEqual(match.status, Match.PENDING)