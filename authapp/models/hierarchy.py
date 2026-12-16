from django.db import models


class Organization(models.Model):
    """Root tenant that owns a hierarchy configuration."""

    name = models.CharField(max_length=255, unique=True)
    logo = models.ImageField(
        upload_to="branding/organizations/",
        blank=True,
        null=True,
        help_text="Shown in the header of this organization's dashboard. Empty = Erde Agro logo.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        ordering = ["name"]


class HierarchyLevel(models.Model):
    """
    Defines a named role type within one Organization's hierarchy.
    level=1 is the highest (e.g. Corporate Admin), increasing values are lower.
    Role names (State Head, Area Officer, etc.) live here — not hardcoded elsewhere.
    """

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="hierarchy_levels",
    )
    name = models.CharField(max_length=100)
    level = models.PositiveIntegerField(
        help_text="1 = highest in hierarchy; larger numbers = lower levels."
    )

    class Meta:
        unique_together = [
            ("organization", "level"),
            ("organization", "name"),
        ]
        ordering = ["organization", "level"]

    def __str__(self) -> str:
        return f"{self.organization.name} › L{self.level}: {self.name}"


class OrgUnit(models.Model):
    """
    A concrete node instance in the hierarchy tree
    (e.g. "Maharashtra Division" at the Area Head level).

    parent / path implement an adjacency-list + materialized-path pattern.
    The `path` field is maintained by `authapp.services.hierarchy.set_org_unit_path`
    and must not be edited directly.
    """

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="org_units",
    )
    hierarchy_level = models.ForeignKey(
        HierarchyLevel,
        on_delete=models.PROTECT,
        related_name="org_units",
    )
    name = models.CharField(max_length=255)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children",
    )
    # Materialized path: "/1/", "/1/3/", "/1/3/7/" — managed by service layer.
    path = models.CharField(max_length=1000, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["organization", "path"]

    def __str__(self) -> str:
        return f"{self.hierarchy_level.name}: {self.name}"


class OrgMembership(models.Model):
    """
    Binds an ORG_USER AppUser to exactly one OrgUnit.
    The effective role name is resolved via org_unit → hierarchy_level → name.
    """

    app_user = models.OneToOneField(
        "authapp.AppUser",
        on_delete=models.CASCADE,
        related_name="org_membership",
    )
    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.CASCADE,
        related_name="members",
    )

    class Meta:
        ordering = ["org_unit"]

    def __str__(self) -> str:
        return f"{self.app_user} → {self.org_unit}"


class OrgUnitFPO(models.Model):
    """
    Association table linking an FpoProfile into the org-unit hierarchy.
    Using a separate table (rather than a FK on FpoProfile) keeps FpoProfile
    decoupled and allows future multi-membership without a schema change.
    """

    fpo_profile = models.OneToOneField(
        "authapp.FpoProfile",
        on_delete=models.CASCADE,
        related_name="org_unit_link",
    )
    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.CASCADE,
        related_name="fpo_links",
    )

    class Meta:
        ordering = ["org_unit"]

    def __str__(self) -> str:
        return f"FPO {self.fpo_profile} → {self.org_unit}"


class FieldOfficer(models.Model):
    """
    A field agent of an Organization who registers farmers without a login.
    Identified only by officer_code, which they enter during farmer sign-up.
    """

    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.PROTECT,
        related_name="field_officers",
    )
    name = models.CharField(max_length=255)
    mobile = models.CharField(max_length=13, blank=True, default="")
    officer_code = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["org_unit", "name"]

    def save(self, *args, **kwargs):
        self.officer_code = self.officer_code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.officer_code} – {self.name}"


class OrgUnitFarmer(models.Model):
    """
    Places a farmer directly under an OrgUnit, without an FPO in between
    (e.g. a farmer selling rubber at a HADCL spoke, under their District Head).
    Independent of FarmerProfile.registered_with_fpo: a farmer can have both.
    """

    class Source(models.TextChoices):
        RUBBER_YARD = "RUBBER_YARD", "Rubber Yard"

    org_unit = models.ForeignKey(
        OrgUnit,
        on_delete=models.PROTECT,
        related_name="farmer_links",
    )
    farmer = models.ForeignKey(
        "authapp.FarmerProfile",
        on_delete=models.CASCADE,
        related_name="org_unit_links",
    )
    source = models.CharField(
        max_length=30,
        choices=Source.choices,
        help_text="Why the farmer is here: the system that added them.",
    )
    details = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Extra information from the source. Rubber Yard: the spoke where the farmer first "
            'joined, e.g. {"spoke_code": "KA-SP-001", "spoke_name": "Diphu Spoke"}. '
            "Never Aadhaar, phone or bank details."
        ),
    )
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["org_unit", "-joined_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["org_unit", "farmer", "source"],
                name="authapp_farmer_once_per_unit_and_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.farmer} → {self.org_unit} ({self.get_source_display()})"
