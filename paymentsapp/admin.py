from django.contrib import admin

from paymentsapp.models import BankAccount


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ("app_user", "account_holder_name", "bank_name", "masked_number", "is_active", "added_by", "created_at")
    list_filter = ("is_active", "app_user__role")
    list_select_related = ("app_user__user",)
    search_fields = ("app_user__user__username", "account_holder_name")
    raw_id_fields = ("app_user",)
    fields = (
        "app_user",
        "account_holder_name",
        "account_number",
        "ifsc",
        "bank_name",
        "branch_name",
        "is_active",
        "added_by",
        "created_at",
    )

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ("added_by", "created_at")
        # A changed account is added as a new one, so the history stays correct.
        return tuple(field for field in self.fields if field != "is_active")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.added_by = request.user.get_username()
        super().save_model(request, obj, form, change)
