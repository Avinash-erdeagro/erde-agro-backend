"""
Server-to-server API for HADCL's Rubber Yard system.

Rubber Yard's spokes look farmers up by mobile number, register new farmers,
link farmers to the HADCL org unit (district) the spoke is in, and keep the bank
accounts HADCL pays them to. A farmer
doesn't need an FPO for this. Units outside RUBBER_YARD_ORGANIZATION_ID are refused.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from authapp.models import AppUser, FarmerProfile, OrgUnit, OrgUnitFarmer
from authapp.services import get_or_create_locality
from paymentsapp.models import BankAccount
from paymentsapp.services import save_bank_account

User = get_user_model()


def find_farmers_by_mobile(contact_number: str):
    """Every farmer with this (normalised, +91…) number, whichever FPO they belong to, if any."""
    return (
        FarmerProfile.objects.filter(contact_number=contact_number)
        .select_related("locality", "registered_with_fpo")
        .prefetch_related("org_unit_links", "app_user__bank_accounts")
        .order_by("id")
    )


def find_farmer(farmer_id: int) -> FarmerProfile | None:
    return FarmerProfile.objects.select_related("locality", "registered_with_fpo").filter(pk=farmer_id).first()


def get_rubber_yard_org_unit(org_unit_id: int) -> OrgUnit | None:
    """The org unit, only if it belongs to the HADCL organization; otherwise None."""
    org_id = settings.RUBBER_YARD_ORGANIZATION_ID
    if org_id is None:
        return None
    return OrgUnit.objects.filter(pk=org_unit_id, organization_id=org_id).first()


def link_farmer(*, farmer: FarmerProfile, org_unit: OrgUnit, details: dict) -> OrgUnitFarmer:
    """Place the farmer under the org unit. If they're already there, nothing changes:
    `details` keeps the spoke where they first joined.
    """
    link, _ = OrgUnitFarmer.objects.get_or_create(
        org_unit=org_unit,
        farmer=farmer,
        source=OrgUnitFarmer.Source.RUBBER_YARD,
        defaults={"details": details},
    )
    return link


@transaction.atomic
def register_farmer(*, org_unit: OrgUnit, details: dict, validated_data: dict) -> FarmerProfile:
    """Create a farmer (no FPO) and place them under the org unit: both happen, or neither.

    They get a login with their mobile number and no password: farmers sign in by OTP.
    """
    user = User(username=validated_data["contact_number"])
    user.set_unusable_password()
    user.save()

    farmer = FarmerProfile.objects.create(
        app_user=AppUser.objects.create(user=user, role=AppUser.Role.FARMER),
        locality=get_or_create_locality(validated_data["locality"]),
        farmer_name=validated_data["farmer_name"],
        contact_number=validated_data["contact_number"],
        aadhaar_number=validated_data["aadhaar_number"],
    )
    link_farmer(farmer=farmer, org_unit=org_unit, details=details)
    return farmer


@transaction.atomic
def save_farmer_bank_account(
    *, farmer: FarmerProfile, org_unit: OrgUnit, details: dict, added_by: str, bank_account: dict
) -> BankAccount:
    """Save the account and link the farmer: HADCL can only read the accounts of farmers linked to it."""
    link_farmer(farmer=farmer, org_unit=org_unit, details=details)
    return save_bank_account(app_user=farmer.app_user, added_by=added_by, details=bank_account)


def find_bank_accounts(farmer_ids: list[int]):
    """The active bank accounts of these farmers, only those linked to the HADCL organization."""
    linked_farmers = OrgUnitFarmer.objects.filter(
        farmer_id__in=farmer_ids,
        source=OrgUnitFarmer.Source.RUBBER_YARD,
        org_unit__organization_id=settings.RUBBER_YARD_ORGANIZATION_ID,
    ).values("farmer_id")
    return (
        BankAccount.objects.filter(is_active=True, app_user__farmer_profile__in=linked_farmers)
        .select_related("app_user__farmer_profile")
        .order_by("app_user__farmer_profile")
    )
