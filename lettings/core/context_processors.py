from django.urls import NoReverseMatch, reverse

# (label, url name, url prefix used to highlight the active item)
LANDLORD_NAV = [
    ("Dashboard", "dashboard:home", "/dashboard/"),
    ("Properties", "properties:list", "/properties/"),
    ("Tenancies", "tenancies:list", "/tenancies/"),
    ("Rent & payments", "ledger:overview", "/rent/"),
    ("Bank", "banking:home", "/bank/"),
    ("Messages", "messaging:home", "/messages/"),
    ("Utilities", "utilities:home", "/utilities/"),
    ("Deposits", "deposits:home", "/deposits/"),
    ("Maintenance", "maintenance:home", "/maintenance/"),
    ("Documents", "documents:home", "/documents/"),
]

PORTAL_NAV = [
    ("Home", "portal:home", "/my/", True),
    ("Rent", "portal:payments", "/my/rent/", False),
    ("Bills", "portal:bills", "/my/bills/", False),
    ("Documents", "portal:documents", "/my/documents/", False),
    ("Help", "portal:maintenance", "/my/maintenance/", False),
]


def _items(spec, path):
    items = []
    for entry in spec:
        label, name, prefix = entry[0], entry[1], entry[2]
        exact = entry[3] if len(entry) > 3 else False
        try:
            url = reverse(name)
        except NoReverseMatch:
            continue
        active = path == prefix if exact else path.startswith(prefix)
        items.append({"label": label, "url": url, "active": active})
    return items


def navigation(request):
    path = getattr(request, "path", "")
    from django.conf import settings

    return {
        "signup_open": getattr(settings, "SIGNUP_MODE", "open") == "open",
        "landlord_nav": _items(LANDLORD_NAV, path),
        "portal_nav": _items(PORTAL_NAV, path),
    }
