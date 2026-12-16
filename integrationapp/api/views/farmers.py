from rest_framework import status

from authapp.api.response_codes import ResponseCode
from authapp.api.responses import api_response
from authapp.api.views.base import BaseAPIView
from authapp.models import FarmerProfile
from integrationapp.api.permissions import HasRubberYardApiKey
from integrationapp.api.serializers import (
    MobileQuerySerializer,
    RubberYardFarmerCreateSerializer,
    RubberYardFarmerSerializer,
    RubberYardLinkSerializer,
)
from integrationapp.services import (
    find_farmers_by_mobile,
    get_rubber_yard_org_unit,
    link_farmer,
    register_farmer,
)


class RubberYardAPIView(BaseAPIView):
    """Called by the Rubber Yard backend with its API key, never by a signed-in user."""

    authentication_classes = []
    permission_classes = [HasRubberYardApiKey]

    def wrong_org_unit(self):
        return api_response(
            success=False,
            message="This org unit is not part of the HADCL organization.",
            code=ResponseCode.VALIDATION_ERROR,
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class RubberYardFarmerLookupView(RubberYardAPIView):
    """GET ?mobile=9876543210 → every farmer with that number (empty list if none)."""

    def get(self, request):
        query = MobileQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)

        farmers = find_farmers_by_mobile(query.validated_data["mobile"])
        return api_response(
            success=True,
            message="Farmers with this mobile number.",
            code=ResponseCode.DATA_FETCHED,
            result={"farmers": RubberYardFarmerSerializer(farmers, many=True).data},
        )


class RubberYardFarmerCreateView(RubberYardAPIView):
    """POST a new farmer, placed under one of HADCL's org units (no FPO)."""

    def post(self, request):
        serializer = RubberYardFarmerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)

        org_unit = get_rubber_yard_org_unit(data.pop("org_unit_id"))
        if org_unit is None:
            return self.wrong_org_unit()

        farmer = register_farmer(org_unit=org_unit, details=data.pop("details"), validated_data=data)
        return api_response(
            success=True,
            message="Farmer registered.",
            code=ResponseCode.FARMER_CREATED,
            result=RubberYardFarmerSerializer(farmer).data,
            status_code=status.HTTP_201_CREATED,
        )


class RubberYardFarmerLinkView(RubberYardAPIView):
    """POST → place an existing farmer under one of HADCL's org units. Safe to repeat."""

    def post(self, request, farmer_id):
        serializer = RubberYardLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        org_unit = get_rubber_yard_org_unit(data["org_unit_id"])
        if org_unit is None:
            return self.wrong_org_unit()

        farmer = FarmerProfile.objects.select_related("locality", "registered_with_fpo").filter(pk=farmer_id).first()
        if farmer is None:
            return api_response(
                success=False,
                message="Farmer not found.",
                code=ResponseCode.FARMER_NOT_FOUND,
                status_code=status.HTTP_404_NOT_FOUND,
            )

        link_farmer(farmer=farmer, org_unit=org_unit, details=data["details"])
        return api_response(
            success=True,
            message="Farmer linked.",
            code=ResponseCode.UPDATED,
            result=RubberYardFarmerSerializer(farmer).data,
        )
