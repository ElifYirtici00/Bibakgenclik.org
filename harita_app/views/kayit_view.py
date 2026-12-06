from django.conf import settings
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from harita_app.forms import KayitForm
from harita_app.models.Gonullu import Gonullu
from harita_app.notifications import send_notification


@sensitive_variables("form", "user")
@sensitive_post_parameters("password", "email", "tc_no", "telefon", "motivasyon")
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def kayit_view(request):
    if request.method == "POST":
        form = KayitForm(request.POST)
        if not form.is_valid():
            for errors in form.errors.values():
                for error in errors:
                    messages.error(request, error)
            return render(request, "harita_app/kayit.html")

        user = form.save(commit=False)
        user.set_password(form.cleaned_data["password"])
        try:
            with transaction.atomic():
                user.save()
                Gonullu.objects.create(
                    user=user,
                    tc_no=form.cleaned_data["tc_no"],
                    telefon=form.cleaned_data["telefon"],
                    motivasyon=form.cleaned_data["motivasyon"],
                    edevlet_onayli=not settings.VOLUNTEER_APPROVAL_REQUIRED,
                )
        except IntegrityError:
            messages.error(request, "Bu kullanıcı adı veya T.C. Kimlik No zaten kayıtlı.")
            return render(request, "harita_app/kayit.html")

        send_notification(
            "Yeni Gönüllü Kaydı",
            "Yeni bir gönüllü kaydı var. Ayrıntıları yönetim panelinden inceleyebilirsiniz.",
            settings.REGISTRATION_NOTIFICATION_RECIPIENTS,
        )
        if settings.VOLUNTEER_APPROVAL_REQUIRED:
            return render(request, "harita_app/bekleme.html", {"username": user.username})
        messages.success(request, "Kaydınız başarıyla tamamlandı! Giriş yapabilirsiniz.")
        return redirect("giris_view")

    return render(request, "harita_app/kayit.html")
