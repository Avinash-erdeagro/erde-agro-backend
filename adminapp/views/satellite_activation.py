"""
POST /super-admin/satellite/activate/ — SUPER_ADMIN only.

Body: {"farm_ids": [1, 2, ...], "months": 12}

Orders the picked farms on IrriWatch (at most 50 farms per API call), then
emails the IrriWatch team to start data on them. Farms that can't be sent
(no crop, already active, bad boundary, ...) are returned as skipped.
"""

from rest_framework import serializers
from rest_framework.views import APIView

from authapp.api.permissions import IsSuperAdmin
from authapp.api.response_codes import ResponseCode
from authapp.api.responses import api_response
from satelliteapp.services.activation import activate_farms

# Each 50 farms is one IrriWatch call; keep the whole request well inside
# gunicorn's 120s timeout.
MAX_FARMS_PER_REQUEST = 300


class _ActivationInput(serializers.Serializer):
    farm_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        min_length=1,
        max_length=MAX_FARMS_PER_REQUEST,
    )
    months = serializers.IntegerField(min_value=1, max_value=36)


class SuperAdminSatelliteActivationView(APIView):
    permission_classes = [IsSuperAdmin]

    def post(self, request):
        data = _ActivationInput(data=request.data)
        if not data.is_valid():
            return api_response(
                success=False,
                message="Invalid request.",
                code=ResponseCode.VALIDATION_ERROR,
                result=data.errors,
                status_code=400,
            )

        activation, report = activate_farms(
            data.validated_data["farm_ids"],
            data.validated_data["months"],
            requested_by=getattr(request.user, "appuser", None),
        )

        sent = len(report["submitted"]) + len(report["unmapped"])
        return api_response(
            success=True,
            message=f"{sent} farm(s) sent in {len(report['orders'])} order(s).",
            code=ResponseCode.SATELLITE_ACTIVATION_SUBMITTED,
            result={
                "request_id": activation.pk,
                **report,
                "email": {
                    "sent": activation.email_sent_at is not None,
                    "recipients": activation.email_recipients,
                    "error": activation.email_error,
                },
            },
        )
