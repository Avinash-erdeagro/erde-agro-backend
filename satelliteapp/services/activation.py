"""
Super-admin "send farms for satellite activation".

The picked farms (from any farmers / FPOs) are ordered on IrriWatch, at most
ORDER_BATCH_SIZE farms per API call, and the IrriWatch team is then emailed
the order(s) so they start processing data on them. Everything is recorded on
a SatelliteActivationRequest.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from farmerapp.models import Farm
from satelliteapp.models import SatelliteActivationRequest
from satelliteapp.services.order_submit import submit_farms, with_order_details

logger = logging.getLogger(__name__)

ORDER_BATCH_SIZE = 50


def _farm_label(farm):
    profile = getattr(farm.farmer, "farmer_profile", None)
    return {
        "farm_id": farm.id,
        "farm_name": farm.farm_name or f"Farm #{farm.id}",
        "farmer_name": profile.farmer_name if profile else None,
        "area": round(farm.area or 0, 2),
    }


def _build_report(activation, raw, farms_by_id, missing_ids):
    """Turn order_submit's report (ids / (id, reason) tuples) into JSON-friendly rows."""
    subs = {sub.farm_id: sub for sub in activation.subscriptions.all()}

    def submitted_row(farm_id):
        sub = subs.get(farm_id)
        return {
            **_farm_label(farms_by_id[farm_id]),
            "order_uuid": sub.irriwatch_order_uuid if sub else None,
            "field_uuid": sub.irriwatch_field_uuid if sub else None,
        }

    def reason_row(farm_id, reason):
        return {**_farm_label(farms_by_id[farm_id]), "reason": reason}

    return {
        "submitted": [submitted_row(i) for i in raw["submitted"]],
        "unmapped": [submitted_row(i) for i in raw["unmapped"]],
        "skipped": [reason_row(i, r) for i, r in raw["skipped"]]
        + [
            {"farm_id": i, "farm_name": None, "farmer_name": None, "area": None,
             "reason": "farm not found"}
            for i in missing_ids
        ],
        "failed": [reason_row(i, r) for i, r in raw["failed"]],
        "orders": raw["orders"],
    }


def _email_body(activation, report):
    sent = report["submitted"] + report["unmapped"]
    lines = [
        "Hello IrriWatch team,",
        "",
        f"We have created {len(report['orders'])} new order(s) via the API with "
        f"{len(sent)} field(s) in total, for company {settings.IRRIWATCH_ORDER_COMPANY_UUID}.",
        "Please start the satellite data processing for these fields.",
        "",
        f"Subscription duration: {activation.subscription_months} month(s)",
        "",
    ]
    for order_uuid in report["orders"]:
        rows = [r for r in sent if r["order_uuid"] == order_uuid]
        lines.append(f"Order {order_uuid} — {len(rows)} field(s):")
        for r in rows:
            lines.append(
                f"  - {r['farm_name']} (farm-{r['farm_id']}), {r['area']} acres, "
                f"field uuid {r['field_uuid'] or 'n/a'}"
            )
        lines.append("")
    lines += [
        "Thank you,",
        "Erde Agro",
        "",
        f"(Erde Agro activation request #{activation.pk})",
    ]
    return "\n".join(lines)


def send_activation_email(activation, report):
    """Email the IrriWatch team about the new orders. Never raises; the
    outcome is stored on the activation request."""
    to = settings.IRRIWATCH_ACTIVATION_EMAIL_TO
    cc = settings.IRRIWATCH_ACTIVATION_EMAIL_CC
    activation.email_recipients = to + cc

    if not report["orders"]:
        activation.email_error = "No farms were submitted, so no email was sent."
    elif not settings.EMAIL_HOST or not to:
        activation.email_error = (
            "Email not configured (set EMAIL_HOST and IRRIWATCH_ACTIVATION_EMAIL_TO)."
        )
    else:
        try:
            EmailMessage(
                subject=(
                    f"Erde Agro: {len(report['orders'])} new IrriWatch order(s) — "
                    "please start satellite data"
                ),
                body=_email_body(activation, report),
                from_email=settings.DEFAULT_FROM_EMAIL or None,
                to=to,
                cc=cc,
            ).send(fail_silently=False)
            activation.email_sent_at = timezone.now()
            activation.email_error = None
        except Exception as exc:  # the orders already exist; don't fail the request
            logger.exception("Activation email failed for request %s", activation.pk)
            activation.email_error = f"Email failed: {exc}"

    activation.save(update_fields=["email_recipients", "email_sent_at", "email_error"])


def activate_farms(farm_ids, months, requested_by=None):
    """Order the given farms on IrriWatch (≤50 per call), email the IrriWatch
    team, and return (activation_request, report)."""
    farm_ids = list(dict.fromkeys(farm_ids))  # de-duplicate, keep order
    activation = SatelliteActivationRequest.objects.create(
        requested_by=requested_by,
        subscription_months=months,
        farm_ids=farm_ids,
    )

    farms = list(
        with_order_details(Farm.objects.filter(id__in=farm_ids))
        .select_related("farmer__farmer_profile")
    )
    farms_by_id = {f.id: f for f in farms}
    missing_ids = [i for i in farm_ids if i not in farms_by_id]

    raw = submit_farms(
        farms,
        settings.IRRIWATCH_ORDER_COMPANY_UUID,
        months,
        payment_reference=f"ADMIN-ACTIVATION-{activation.pk}",
        batch_size=ORDER_BATCH_SIZE,
        activation_request=activation,
        label=f"activation #{activation.pk}",
    )

    report = _build_report(activation, raw, farms_by_id, missing_ids)

    activation.order_uuids = report["orders"]
    activation.report = report
    activation.save(update_fields=["order_uuids", "report"])

    send_activation_email(activation, report)
    return activation, report
