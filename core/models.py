from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Lightweight audit trail: who did what, to which record, and when."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    action = models.CharField(max_length=200)
    model_name = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=50, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        who = self.user.username if self.user else 'system'
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {who}: {self.action}"


def log_action(user, action, obj=None):
    AuditLog.objects.create(
        user=user if (user and user.is_authenticated) else None,
        action=action,
        model_name=obj.__class__.__name__ if obj is not None else '',
        object_id=str(getattr(obj, 'pk', '')) if obj is not None else '',
    )
