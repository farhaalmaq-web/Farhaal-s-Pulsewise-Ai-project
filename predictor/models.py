from django.db import models


class RiskCheck(models.Model):
    """One filled form and its result. No names or emails are stored."""

    # Which browser made this check (Django session), so each visitor only sees their own history.
    session_key = models.CharField(max_length=40, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # What the user entered
    age = models.PositiveSmallIntegerField()
    male = models.BooleanField()
    height_cm = models.FloatField()
    weight_kg = models.FloatField()
    smoke = models.BooleanField()
    alco = models.BooleanField()
    active = models.BooleanField()

    # What the model answered
    bmi = models.FloatField()
    risk_percent = models.FloatField()
    high_risk = models.BooleanField()
    body_age = models.PositiveSmallIntegerField(null=True, blank=True)  # empty means "65+"
    reasons = models.JSONField(default=list)

    class Meta:
        ordering = ["-created_at"]  # newest first

    def __str__(self):
        return f"Check #{self.id}: {self.risk_percent}% ({self.created_at:%d %b %Y %H:%M})"

    def inputs(self):
        """The answers in the same format predict_risk() uses."""
        return {
            "age": self.age,
            "gender": int(self.male),
            "height_cm": self.height_cm,
            "weight_kg": self.weight_kg,
            "smoke": int(self.smoke),
            "alco": int(self.alco),
            "active": int(self.active),
        }

    def result(self):
        """The saved result in the same format predict_risk() returns."""
        return {
            "risk_percent": self.risk_percent,
            "high_risk": self.high_risk,
            "bmi": self.bmi,
            "reasons": self.reasons,
            "body_age": self.body_age,
        }


class ChatMessage(models.Model):
    """One message in the Health Buddy chat, linked to a risk check."""

    ROLE_CHOICES = [("user", "User"), ("bot", "Health Buddy")]

    risk_check = models.ForeignKey(RiskCheck, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=4, choices=ROLE_CHOICES)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]  # oldest first, like a chat

    def __str__(self):
        return f"{self.get_role_display()}: {self.text[:50]}"
