def expected_score(rating_a, rating_b):
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

def new_ratings(winner_rating, loser_rating, k=32):
    exp_winner = expected_score(winner_rating, loser_rating)
    exp_loser = 1 - exp_winner
    new_winner = round(winner_rating + k * (1 - exp_winner))
    new_loser = round(loser_rating + k * (0 - exp_loser))
    return new_winner, new_loser