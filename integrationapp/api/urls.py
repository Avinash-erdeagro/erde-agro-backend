from django.urls import path

from integrationapp.api.views import (
    RubberYardBankAccountSaveView,
    RubberYardBankAccountsView,
    RubberYardFarmerCreateView,
    RubberYardFarmerLinkView,
    RubberYardFarmerLookupView,
)

urlpatterns = [
    path("rubber-yard/farmers/lookup/", RubberYardFarmerLookupView.as_view(), name="rubber-yard-farmer-lookup"),
    path("rubber-yard/farmers/", RubberYardFarmerCreateView.as_view(), name="rubber-yard-farmer-create"),
    path("rubber-yard/farmers/<int:farmer_id>/link/", RubberYardFarmerLinkView.as_view(), name="rubber-yard-farmer-link"),
    path(
        "rubber-yard/farmers/<int:farmer_id>/bank-account/",
        RubberYardBankAccountSaveView.as_view(),
        name="rubber-yard-bank-account-save",
    ),
    path("rubber-yard/bank-accounts/", RubberYardBankAccountsView.as_view(), name="rubber-yard-bank-accounts"),
]
