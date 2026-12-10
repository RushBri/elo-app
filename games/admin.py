from django.contrib import admin
from .models import Category, Game,Match,GameRating,CategoryRating,Friendship

admin.site.register(Category)
admin.site.register(Game)
admin.site.register(Match)
admin.site.register(GameRating)
admin.site.register(CategoryRating)
admin.site.register(Friendship)

