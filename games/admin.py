from django.contrib import admin
from .models import Category, Game,Match,GameRating

admin.site.register(Category)
admin.site.register(Game)
admin.site.register(Match)
admin.site.register(GameRating)
