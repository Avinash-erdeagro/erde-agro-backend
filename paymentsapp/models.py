from django.core.validators import RegexValidator
from django.db import models

account_number_validator = RegexValidator(r"^[0-9]{9,18}$", "Enter a valid account number: 9 to 18 digits.")
ifsc_validator = RegexValidator(
    r"^[A-Z]{4}0[A-Z0-9]{6}$", "Enter a valid IFSC: 11 characters in capitals, e.g. SBIN0001234."
)


class BankAccount(models.Model):
    """A bank account of any kind of user: a farmer, an FPO, a client.

    A user has one active account. When it changes, the old one is made
    inactive and kept, so there's a history of where money could have gone.
    """

    app_user = models.ForeignKey("authapp.AppUser", on_delete=models.PROTECT, related_name="bank_accounts")
    account_holder_name = models.CharField(max_length=255, help_text="As printed in the passbook.")
    account_number = models.CharField(max_length=18, validators=[account_number_validator])
    ifsc = models.CharField("IFSC", max_length=11, validators=[ifsc_validator])
    bank_name = models.CharField(max_length=150)
    branch_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)
    added_by = models.CharField(
        max_length=150, help_text="Who entered it: a username here, or a Rubber Yard staff code, e.g. SPOP0001."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["app_user"],
                condition=models.Q(is_active=True),
                name="paymentsapp_one_active_account_per_user",
                violation_error_message="This user already has an active bank account. Make that one inactive first.",
            ),
        ]

    @property
    def masked_number(self) -> str:
        """Only the last 4 digits, for lists and logs."""
        return f"••••{self.account_number[-4:]}"

    def __str__(self) -> str:
        return f"{self.bank_name} {self.masked_number}"
