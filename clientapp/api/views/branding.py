from rest_framework import status

from authapp.api.responses import api_response
from authapp.api.response_codes import ResponseCode
from clientapp.api.views.base import ClientScopedAPIView


class ClientBrandingView(ClientScopedAPIView):
    """
    GET /client/branding/

    Name, logo and tagline of the calling client, for the dashboard header.
    logo_url is null when no logo is uploaded. It is a signed S3 URL that
    expires, so fetch it on page load instead of storing it.
    """

    def get(self, request):
        client = self.client_profile
        return api_response(
            success=True,
            message="Client branding fetched successfully.",
            code=ResponseCode.CLIENT_BRANDING_FETCHED,
            result={
                "name": client.client_name,
                "logo_url": client.logo.url if client.logo else None,
                "tagline": client.tagline,
            },
            status_code=status.HTTP_200_OK,
        )
