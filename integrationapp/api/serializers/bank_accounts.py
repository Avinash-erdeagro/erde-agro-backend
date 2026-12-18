from rest_framework import serializers

from paymentsapp.models import BankAccount, ifsc_validator

from .farmers import RubberYardLinkSerializer


class IfscField(serializers.CharField):
    """An IFSC in any case, saved in capitals."""

    def to_internal_value(self, data):
        return super().to_internal_value(data).upper()


class BankAccountDetailsSerializer(serializers.ModelSerializer):
    ifsc = IfscField(max_length=11, validators=[ifsc_validator])

    class Meta:
        model = BankAccount
        fields = ["account_holder_name", "account_number", "ifsc", "bank_name", "branch_name"]


class RubberYardBankAccountSaveSerializer(RubberYardLinkSerializer):
    """A farmer's bank account, the staff code of who entered it, and where to link the farmer."""

    added_by = serializers.CharField(max_length=150)
    bank_account = BankAccountDetailsSerializer()


class FarmerIdsSerializer(serializers.Serializer):
    farmer_ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=500)


class FarmerBankAccountSerializer(serializers.ModelSerializer):
    """The full account number: only for paying the farmer."""

    farmer_id = serializers.IntegerField(source="app_user.farmer_profile.id")

    class Meta:
        model = BankAccount
        fields = [
            "farmer_id",
            "account_holder_name",
            "account_number",
            "ifsc",
            "bank_name",
            "branch_name",
            "added_by",
            "created_at",
        ]
        read_only_fields = fields
