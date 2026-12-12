from django import forms

YES_NO = [(1, "Yes"), (0, "No")]


class RiskForm(forms.Form):
    age = forms.IntegerField(min_value=18, max_value=100, initial=30, label="Age")
    gender = forms.TypedChoiceField(
        choices=[(1, "Male"), (0, "Female")],
        coerce=int,
        widget=forms.RadioSelect,
        label="Gender",
    )
    height_cm = forms.FloatField(min_value=120, max_value=220, initial=170, label="Height (cm)")
    weight_kg = forms.FloatField(min_value=30, max_value=200, initial=70, label="Weight (kg)")
    smoke = forms.TypedChoiceField(choices=YES_NO, coerce=int, widget=forms.RadioSelect, label="Do you smoke?")
    alco = forms.TypedChoiceField(choices=YES_NO, coerce=int, widget=forms.RadioSelect, label="Do you drink alcohol?")
    active = forms.TypedChoiceField(choices=YES_NO, coerce=int, widget=forms.RadioSelect, label="Do you exercise regularly?")