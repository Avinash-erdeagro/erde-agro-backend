from authapp.api.response_codes import ResponseCode
from authapp.api.responses import api_response
from integrationapp.api.serializers import (
    FarmerBankAccountSerializer,
    FarmerIdsSerializer,
    RubberYardBankAccountSaveSerializer,
    RubberYardFarmerSerializer,
)
from integrationapp.services import (
    find_bank_accounts,
    find_farmer,
    get_rubber_yard_org_unit,
    save_farmer_bank_account,
)

from .farmers import RubberYardAPIView


class RubberYardBankAccountSaveView(RubberYardAPIView):
    """PUT a farmer's bank account. It replaces the one they had. Also links them to the org unit."""

    def put(self, request, farmer_id):
        serializer = RubberYardBankAccountSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        org_unit = get_rubber_yard_org_unit(data["org_unit_id"])
        if org_unit is None:
            return self.wrong_org_unit()
        farmer = find_farmer(farmer_id)
        if farmer is None:
            return self.farmer_not_found()

        save_farmer_bank_account(
            farmer=farmer,
            org_unit=org_unit,
            details=data["details"],
            added_by=data["added_by"],
            bank_account=data["bank_account"],
        )
        return api_response(
            success=True,
            message="Bank account saved.",
            code=ResponseCode.UPDATED,
            result=RubberYardFarmerSerializer(farmer).data,
        )


class RubberYardBankAccountsView(RubberYardAPIView):
    """POST {"farmer_ids": [...]} → their full bank accounts, for paying them. Changes nothing.

    Farmers without an account, or not linked to HADCL, are left out.
    It's a POST so that the farmer IDs stay out of URLs and server logs.
    """

    def post(self, request):
        serializer = FarmerIdsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        accounts = find_bank_accounts(serializer.validated_data["farmer_ids"])
        return api_response(
            success=True,
            message="Bank accounts of these farmers.",
            code=ResponseCode.DATA_FETCHED,
            result={"bank_accounts": FarmerBankAccountSerializer(accounts, many=True).data},
        )
