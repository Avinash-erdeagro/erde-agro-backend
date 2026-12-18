from django.db import transaction

from authapp.models import AppUser
from paymentsapp.models import BankAccount


@transaction.atomic
def save_bank_account(*, app_user: AppUser, added_by: str, details: dict) -> BankAccount:
    """Make this the user's active account. The earlier one, if any, is kept but made inactive."""
    # The user is locked, so two accounts saved at the same moment can't both become active.
    AppUser.objects.select_for_update().get(pk=app_user.pk)

    current = BankAccount.objects.filter(app_user=app_user, is_active=True).first()
    if current:
        if all(getattr(current, field) == value for field, value in details.items()):
            return current  # the same details sent again
        current.is_active = False
        current.save(update_fields=["is_active"])
    return BankAccount.objects.create(app_user=app_user, added_by=added_by, **details)
