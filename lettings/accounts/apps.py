from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"
    verbose_name = "Accounts"

    def ready(self):
        # The admin uses the app's own login (password + two-factor code), not Django's admin login.
        from django.contrib import admin
        from django.contrib.auth.views import redirect_to_login

        def admin_login(request, extra_context=None):
            return redirect_to_login(request.get_full_path())

        admin.site.login = admin_login
