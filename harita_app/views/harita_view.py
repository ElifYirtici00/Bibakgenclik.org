import logging
from math import isfinite

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST, require_http_methods, require_safe

from harita_app.forms import ZiyaretForm, temiz_ziyaret_fotografi
from harita_app.models.Gonullu import Gonullu
from harita_app.models.Yardim import Yardim
from harita_app.models.Yasli import Yasli
from harita_app.models.ZiyaretFoto import ZiyaretFoto
from harita_app.notifications import send_notification

logger = logging.getLogger(__name__)


def harita_erisimli(user):
    return user.is_active and (
        getattr(getattr(user, "gonullu", None), "edevlet_onayli", False)
        or (
            user.is_staff
            and (user.has_perm("harita_app.view_yasli") or user.has_perm("harita_app.change_yasli"))
        )
    )


def yasli_harita_verisi(kisi):
    enlem, boylam = kisi.enlem, kisi.boylam
    gecerli_konum = isfinite(enlem) and isfinite(boylam) and abs(enlem) <= 90 and abs(boylam) <= 180
    return {
        "id": kisi.pk,
        "ad_soyad": kisi.ad_soyad,
        "enlem": round(enlem, 2) if gecerli_konum else None,
        "boylam": round(boylam, 2) if gecerli_konum else None,
        "ihtiyac": kisi.ihtiyac,
        "son_ziyaret_tarihi": kisi.son_ziyaret_tarihi.strftime("%d.%m.%Y") if kisi.son_ziyaret_tarihi else "Yok",
        "color": kisi.color,
        "badge": kisi.badge,
        "message": kisi.message,
        "renk": kisi.renk,
    }


@never_cache
@user_passes_test(harita_erisimli)
@require_safe
def harita_view(request):
    harita_kisileri = [yasli_harita_verisi(kisi) for kisi in Yasli.objects.order_by("-id")]
    aktif_istekler = Yardim.objects.filter(gonullu__user=request.user, durum="istek_atildi")
    return render(
        request,
        "harita_app/index.html",
        {
            "yaslilar": harita_kisileri,
            "toplam_sayi": len(harita_kisileri),
            "yardim_bekleyenler": sum(kisi["color"] == "red" for kisi in harita_kisileri),
            "aktif_istekler": list(aktif_istekler.values_list("yasli_id", flat=True)),
            "ziyaret_isteyebilir": getattr(getattr(request.user, "gonullu", None), "edevlet_onayli", False),
        },
    )


@never_cache
@user_passes_test(harita_erisimli)
@require_POST
def ziyaret_istegi_olustur(request, yasli_id):
    yasli = get_object_or_404(Yasli, pk=yasli_id)
    with transaction.atomic():
        gonullu = get_object_or_404(Gonullu.objects.select_for_update(), user=request.user, edevlet_onayli=True)
        istekler = Yardim.objects.filter(yasli=yasli, gonullu=gonullu, durum="istek_atildi")
        olusturuldu = not istekler.exists()
        if olusturuldu:
            istekler.create(yasli=yasli, gonullu=gonullu, durum="istek_atildi")

    if olusturuldu:
        send_notification(
            "bi'BAK: Yeni Ziyaret İsteği",
            "Yeni bir ziyaret isteği var. Ayrıntıları yönetim panelinden inceleyebilirsiniz.",
            settings.VISIT_NOTIFICATION_RECIPIENTS,
        )
        messages.success(request, "Ziyaret isteğiniz alındı! Ekibimiz sizinle iletişime geçecek.")
    else:
        messages.warning(request, "Bu yaşlımız için zaten bekleyen bir isteğiniz bulunuyor.")
    return redirect("harita_view")


@never_cache
@user_passes_test(harita_erisimli)
@sensitive_variables("photos", "images", "form", "saved_files")
@sensitive_post_parameters("aciklama", "hisler")
@require_http_methods(["GET", "HEAD", "POST"])
def create_ziyaret(request, yasli_id):
    gonullu = get_object_or_404(Gonullu, user=request.user, edevlet_onayli=True)
    istekler = Yardim.objects.filter(yasli_id=yasli_id, gonullu=gonullu, durum="istek_atildi")
    yardim = istekler.last()
    if yardim is None:
        messages.warning(request, "Önce ziyaret isteği oluşturmalısınız.")
        return redirect("harita_view")

    if request.method != "POST":
        return render(request, "harita_app/ziyaret.html")

    form = ZiyaretForm({"aciklama": request.POST.get("aciklama", request.POST.get("hisler"))})
    images = request.FILES.getlist("images")
    if not form.is_valid() or not 1 <= len(images) <= 5:
        return render(
            request, "harita_app/ziyaret.html",
            {
                "hata": "Bir açıklama ve 1 ile 5 arasında fotoğraf ekleyiniz.",
                "aciklama": request.POST.get("aciklama", "")[:5000],
            },
            status=400,
        )

    try:
        photos = [temiz_ziyaret_fotografi(image) for image in images]
    except ValidationError as error:
        return render(
            request, "harita_app/ziyaret.html",
            {"hata": error.messages[0], "aciklama": form.cleaned_data["aciklama"]},
            status=400,
        )

    saved_files = []
    try:
        with transaction.atomic():
            # Use the same lock order as request creation and recheck after image validation.
            get_object_or_404(Gonullu.objects.select_for_update(), pk=gonullu.pk, edevlet_onayli=True)
            yardim = istekler.select_for_update().filter(pk=yardim.pk).first()
            if yardim is None:
                messages.warning(request, "Bu ziyaret isteği artık beklemede değil.")
                return redirect("harita_view")
            for photo in photos:
                record = ZiyaretFoto(yardim=yardim)
                record.image.save(photo.name, photo, save=False)
                saved_files.append((record.image.storage, record.image.name))
                record.save()
            yardim.hisler = form.cleaned_data["aciklama"]
            yardim.durum = "tamamlandi"
            yardim.yardim_tarihi = timezone.now()
            yardim.save(update_fields=["hisler", "durum", "yardim_tarihi"])
    except Exception:
        for storage, name in saved_files:
            try:
                storage.delete(name)
            except OSError:
                logger.warning("A failed visit upload could not be removed.")
        raise

    mail_sent = send_notification(
        "💚 İyi ki Varsın! Ziyaretin İçin Teşekkürler",
        "Ziyaretiniz ve katkınız için teşekkür ederiz. Yeni ziyaretlerde görüşmek üzere!",
        [request.user.email] if request.user.email else [],
    )
    message = "Ziyaretiniz başarıyla tamamlandı!"
    if mail_sent:
        message += " Teşekkür mesajınız gönderildi."
    messages.success(request, message)
    return redirect("harita_view")


@never_cache
@user_passes_test(harita_erisimli)
@require_safe
def search_yaslilar(request):
    query = request.GET.get("q", "").strip()[:100]
    yaslilar = Yasli.objects.filter(ad_soyad__icontains=query).order_by("-id")
    return JsonResponse({"results": [yasli_harita_verisi(kisi) for kisi in yaslilar]})


@never_cache
@login_required
@require_POST
def cikis_yap_view(request):
    logout(request)
    return redirect("giris_view")
