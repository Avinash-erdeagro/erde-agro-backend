from rest_framework import status

from authapp.api.responses import api_response
from authapp.api.response_codes import ResponseCode
from orgapp.api.views.base import OrgScopedAPIView


class OrgBrandingView(OrgScopedAPIView):
    """
    GET /org/branding/

    Name and logo of the caller's organization, for the dashboard header.
    logo_url is null when no logo is uploaded. It is a signed S3 URL that
    expires, so fetch it on page load instead of storing it.
    """

    def get(self, request):
        organization = self.org_unit.organization
        return api_response(
            success=True,
            message="Organization branding fetched successfully.",
            code=ResponseCode.ORG_BRANDING_FETCHED,
            result={
                "name": organization.name,
                "logo_url": organization.logo.url if organization.logo else None,
            },
            status_code=status.HTTP_200_OK,
        )
