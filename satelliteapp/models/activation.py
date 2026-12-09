from django.db import models


class SatelliteActivationRequest(models.Model):
    """
    One "send for satellite activation" action by a super admin: the farms they
    picked, what happened to each (IrriWatch orders of up to 50 farms each), and
    whether the IrriWatch team was emailed. Subscriptions created or reused by
    the request point back here via FarmSatelliteSubscription.activation_request.
    """

    requested_by = models.ForeignKey(
        "authapp.AppUser",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="satellite_activation_requests",
    )
    subscription_months = models.PositiveIntegerField()
    farm_ids = models.JSONField(default=list, help_text="Farm ids as selected.")
    order_uuids = models.JSONField(default=list, help_text="IrriWatch orders created.")
    report = models.JSONField(
        default=dict,
        help_text="Per-farm outcome: submitted / unmapped / skipped / failed.",
    )

    email_recipients = models.JSONField(default=list, blank=True)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    email_error = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Activation #{self.pk} ({len(self.farm_ids)} farms)"
