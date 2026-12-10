from django.contrib.auth.models import User
from django.db.models import Q
from .models import Friendship

def get_friends(user):
    rows = Friendship.objects.filter(
        Q(from_user=user) | Q(to_user=user),
        accepted=True,
    )
    friend_ids = {
        row.to_user_id if row.from_user_id == user.id else row.from_user_id
        for row in rows
    }
    return User.objects.filter(id__in=friend_ids)