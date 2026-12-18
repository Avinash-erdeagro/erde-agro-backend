from django.contrib.auth import get_user_model
from rest_framework import serializers

from authapp.api.serializers.locality import LocalitySerializer
from authapp.models import FarmerProfile, OrgUnitFarmer
from authapp.services import normalize_indian_phone_number

User = get_user_model()


class IndianMobileField(serializers.CharField):
    """A mobile number in any usual form, normalised to farmapp's +91XXXXXXXXXX."""

    def to_internal_value(self, data):
        try:
            return normalize_indian_phone_number(super().to_internal_value(data))
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class MobileQuerySerializer(serializers.Serializer):
    mobile = IndianMobileField()


class RubberYardFarmerSerializer(serializers.ModelSerializer):
    """The farmer details Rubber Yard shows at the spoke and copies onto receipts."""

    farmer_id = serializers.IntegerField(source="id")
    village = serializers.CharField(source="locality.village", default="")
    district = serializers.CharField(source="locality.district", default="")
    fpo_id = serializers.IntegerField(source="registered_with_fpo_id", allow_null=True)
    # The org units Rubber Yard has already placed this farmer under.
    linked_org_unit_ids = serializers.SerializerMethodField()
    fpo_name = serializers.CharField(source="registered_with_fpo.fpo_name", default="")
    bank_account = serializers.SerializerMethodField()

    class Meta:
        model = FarmerProfile
        fields = [
            "farmer_id", "farmer_name", "contact_number", "village", "district",
            "fpo_id", "fpo_name", "linked_org_unit_ids", "bank_account",
        ]
        read_only_fields = fields

    def get_linked_org_unit_ids(self, farmer):
        return [
            link.org_unit_id
            for link in farmer.org_unit_links.all()
            if link.source == OrgUnitFarmer.Source.RUBBER_YARD
        ]

    def get_bank_account(self, farmer):
        """Enough for the operator to recognise it, never the full number. None if there isn't one."""
        for account in farmer.app_user.bank_accounts.all():
            if account.is_active:
                return {"bank_name": account.bank_name, "last_digits": account.account_number[-4:]}
        return None


class SpokeDetailsSerializer(serializers.Serializer):
    """What OrgUnitFarmer.details keeps for Rubber Yard. Anything else sent is dropped."""

    spoke_code = serializers.CharField(max_length=20)
    spoke_name = serializers.CharField(max_length=100)


class RubberYardLinkSerializer(serializers.Serializer):
    """Which HADCL org unit the farmer goes under, and the spoke they came through."""

    org_unit_id = serializers.IntegerField()
    details = SpokeDetailsSerializer()


class RubberYardFarmerCreateSerializer(RubberYardLinkSerializer):
    """A new farmer, plus where they go (org_unit_id and details)."""

    farmer_name = serializers.CharField(max_length=255)
    contact_number = IndianMobileField()
    aadhaar_number = serializers.CharField(max_length=50)
    locality = LocalitySerializer()

    def validate_contact_number(self, value):
        # A farmer's username is their mobile number.
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A farmer with this contact number already exists.")
        return value
