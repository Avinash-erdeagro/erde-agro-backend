"""
Single-FPO views for the super-admin FPO detail page — SUPER_ADMIN only.

  GET /super-admin/fpos/<id>/          FPO info, org placement and summary stats
  GET /super-admin/fpos/<id>/farms/    every farm with crop details, satellite status,
                                       boundary and data-quality issues (overlaps etc.)
  GET /super-admin/fpos/<id>/farmers/  every farmer with farm count and total area
  GET /super-admin/farmers/independent/  farmers not in any FPO / organization
  GET /super-admin/farmers/<id>/farms/   one farmer's farms (same rows as the FPO farms list)
"""

import json
from collections import Counter

from django.db.models import Count, OuterRef, Prefetch, Subquery, Sum
from rest_framework.views import APIView

from authapp.api.permissions import IsSuperAdmin
from authapp.api.response_codes import ResponseCode
from authapp.api.responses import api_response
from authapp.models import FarmerProfile, FpoProfile
from farmerapp.models import Farm, FarmCrop, FarmSatelliteSubscription
from satelliteapp.models.provider import SatelliteResult
from satelliteapp.services.farm_checks import check_farms

# Status shown for farms that have never had a satellite subscription.
NOT_SENT = "NOT_SENT"


def _fpo_not_found():
    return api_response(
        success=False,
        message="FPO not found.",
        code=ResponseCode.FPO_NOT_FOUND,
        result=None,
        status_code=404,
    )


def _locality(locality):
    if not locality:
        return None
    return {
        "district": locality.district,
        "state": locality.state,
        "pin_code": getattr(locality, "pin_code", None),
    }


def with_farm_details(farms):
    """Prefetch/annotate what farm rows need: farmer, lookups, active crop,
    subscriptions (newest first) and the latest satellite observation date."""
    latest_observation = (
        SatelliteResult.objects.filter(order_farm__farm=OuterRef("pk"))
        .order_by("-observation_date")
        .values("observation_date")[:1]
    )
    return (
        farms.select_related(
            "farmer__farmer_profile__registered_with_fpo", "soil_type", "irrigation_type"
        )
        .prefetch_related(
            Prefetch(
                "crops",
                queryset=FarmCrop.objects.filter(is_active=True).select_related(
                    "primary_crop", "intercrop"
                ),
                to_attr="active_crops",
            ),
            Prefetch(
                "satellite_subscriptions",
                queryset=FarmSatelliteSubscription.objects.order_by("-created_at"),
                to_attr="subscriptions_newest_first",
            ),
        )
        .annotate(latest_observation_date=Subquery(latest_observation))
        .order_by("id")
    )


def _fpo_farms(fpo):
    return with_farm_details(Farm.objects.filter(farmer__farmer_profile__registered_with_fpo=fpo))


def crop_details(crop):
    """Active crop, with whether each name was chosen from the list or typed by hand."""
    if crop is None:
        return None
    return {
        "name": crop.primary_crop_name,
        "source": "LIST" if crop.primary_crop_id else "CUSTOM",
        "variety": crop.primary_crop_variety or None,
        "intercrop": crop.intercrop_name,
        "intercrop_source": (
            "LIST" if crop.intercrop_id else ("CUSTOM" if crop.custom_intercrop_name else None)
        ),
        "intercrop_variety": crop.intercrop_variety or None,
        "plantation_date": crop.plantation_date.isoformat() if crop.plantation_date else None,
    }


def current_subscription(farm):
    return farm.subscriptions_newest_first[0] if farm.subscriptions_newest_first else None


def _satellite_status(farm):
    sub = current_subscription(farm)
    return sub.status if sub else NOT_SENT


class SuperAdminFPODetailView(APIView):
    """GET /super-admin/fpos/<id>/ — FPO info, org placement and summary stats."""

    permission_classes = [IsSuperAdmin]

    def get(self, request, pk):
        fpo = (
            FpoProfile.objects.select_related("locality")
            .prefetch_related("org_unit_link__org_unit__organization", "org_unit_link__org_unit__hierarchy_level")
            .filter(pk=pk)
            .first()
        )
        if fpo is None:
            return _fpo_not_found()

        farms = list(_fpo_farms(fpo))
        status_counts = Counter(_satellite_status(f) for f in farms)

        link = getattr(fpo, "org_unit_link", None)
        unit = link.org_unit if link else None

        return api_response(
            success=True,
            message="FPO details fetched.",
            code=ResponseCode.FPO_DETAILS_FETCHED,
            result={
                "id": fpo.pk,
                "fpo_name": fpo.fpo_name,
                "contact_person_name": fpo.contact_person_name,
                "mobile": fpo.mobile,
                "email": fpo.email,
                "locality": _locality(fpo.locality),
                "organization": (
                    {"id": unit.organization_id, "name": unit.organization.name} if unit else None
                ),
                "org_unit": (
                    {
                        "id": unit.id,
                        "name": unit.name,
                        "level_name": unit.hierarchy_level.name if unit.hierarchy_level else None,
                    }
                    if unit
                    else None
                ),
                "stats": {
                    "farmers": FarmerProfile.objects.filter(registered_with_fpo=fpo).count(),
                    "farms": len(farms),
                    "mapped_area_acres": round(sum(f.area or 0 for f in farms), 2),
                    "satellite_area_acres": round(
                        sum(f.area or 0 for f in farms if f.latest_observation_date), 2
                    ),
                    "satellite_status": dict(status_counts),
                },
            },
        )


def farm_rows(farms):
    """Farm rows with crop, satellite status, boundary and data-quality issues."""
    farms = list(farms)
    issues_by_farm = check_farms(farms)

    result = []
    for farm in farms:
        farmer = farm.farmer.farmer_profile
        crop = farm.active_crops[0] if farm.active_crops else None
        sub = current_subscription(farm)
        result.append(
            {
                "id": farm.id,
                "farm_name": farm.farm_name,
                "farmer_id": farmer.id,
                "farmer_name": farmer.farmer_name,
                "area": round(farm.area or 0, 2),
                "crop": crop_details(crop),
                "soil_type": farm.soil_type.name if farm.soil_type else None,
                "irrigation_type": farm.irrigation_type.name if farm.irrigation_type else None,
                "satellite_status": sub.status if sub else NOT_SENT,
                "subscription_end": sub.subscription_end.isoformat() if sub else None,
                "failure_reason": sub.failure_reason if sub else None,
                "latest_observation_date": (
                    farm.latest_observation_date.isoformat()
                    if farm.latest_observation_date
                    else None
                ),
                "boundary": json.loads(farm.boundary.geojson) if farm.boundary else None,
                "issues": issues_by_farm.get(farm.id, []),
            }
        )
    return result


class SuperAdminFPOFarmsView(APIView):
    """GET /super-admin/fpos/<id>/farms/ — farms with crop, satellite status, boundary and issues."""

    permission_classes = [IsSuperAdmin]

    def get(self, request, pk):
        fpo = FpoProfile.objects.filter(pk=pk).first()
        if fpo is None:
            return _fpo_not_found()

        result = farm_rows(_fpo_farms(fpo))

        return api_response(
            success=True,
            message=f"{len(result)} farm(s) found.",
            code=ResponseCode.FPO_FARMS_FETCHED,
            result=result,
        )


def farmer_rows(farmers):
    """Farmer list rows with farm count and total area."""
    farmers = (
        farmers.select_related("locality")
        .annotate(
            farm_count=Count("app_user__farms", distinct=True),
            total_area=Sum("app_user__farms__area"),
        )
        .order_by("farmer_name")
    )
    return [
        {
            "id": f.id,
            "farmer_name": f.farmer_name,
            "contact_number": f.contact_number,
            "district": f.locality.district if f.locality else None,
            "state": f.locality.state if f.locality else None,
            "farm_count": f.farm_count,
            "total_area": round(f.total_area or 0, 2),
        }
        for f in farmers
    ]


class SuperAdminFPOFarmersView(APIView):
    """GET /super-admin/fpos/<id>/farmers/ — farmers with farm count and total area."""

    permission_classes = [IsSuperAdmin]

    def get(self, request, pk):
        if not FpoProfile.objects.filter(pk=pk).exists():
            return _fpo_not_found()

        result = farmer_rows(FarmerProfile.objects.filter(registered_with_fpo_id=pk))

        return api_response(
            success=True,
            message=f"{len(result)} farmer(s) found.",
            code=ResponseCode.FPO_FARMERS_FETCHED,
            result=result,
        )


class SuperAdminIndependentFarmersView(APIView):
    """GET /super-admin/farmers/independent/ — farmers not registered with any FPO
    (and therefore not under any organization)."""

    permission_classes = [IsSuperAdmin]

    def get(self, request):
        result = farmer_rows(FarmerProfile.objects.filter(registered_with_fpo__isnull=True))
        return api_response(
            success=True,
            message=f"{len(result)} farmer(s) found.",
            code=ResponseCode.INDEPENDENT_FARMERS_FETCHED,
            result=result,
        )


class SuperAdminFarmerFarmsView(APIView):
    """GET /super-admin/farmers/<id>/farms/ — one farmer's info and farms (any farmer)."""

    permission_classes = [IsSuperAdmin]

    def get(self, request, pk):
        farmer = (
            FarmerProfile.objects.select_related("locality", "registered_with_fpo")
            .filter(pk=pk)
            .first()
        )
        if farmer is None:
            return api_response(
                success=False,
                message="Farmer not found.",
                code=ResponseCode.FARMER_NOT_FOUND,
                result=None,
                status_code=404,
            )

        farms = farm_rows(with_farm_details(Farm.objects.filter(farmer__farmer_profile=farmer)))
        fpo = farmer.registered_with_fpo

        return api_response(
            success=True,
            message=f"{len(farms)} farm(s) found.",
            code=ResponseCode.FARMER_FARMS_FETCHED,
            result={
                "farmer": {
                    "id": farmer.id,
                    "farmer_name": farmer.farmer_name,
                    "contact_number": farmer.contact_number,
                    "locality": _locality(farmer.locality),
                    "fpo": {"id": fpo.id, "fpo_name": fpo.fpo_name} if fpo else None,
                },
                "farms": farms,
            },
        )
