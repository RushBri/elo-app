from django import forms
from django.contrib.auth.models import User
from .models import Match

class MatchForm(forms.ModelForm):
    result = forms.ChoiceField(
        choices=[("win", "I won"), ("loss", "I lost")],
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Match
        fields = ["game", "opponent"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)  
        # for now, any user except yourself. Later: filter to friends.
        self.fields["opponent"].queryset = User.objects.exclude(pk=user.pk)