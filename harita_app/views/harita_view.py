# -*- coding: utf-8 -*-
import json
from django.db import models
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from harita_app.models.Gonullu import Gonullu
from harita_app.models.Yardim import Yardim
from harita_app.models.Yasli import Yasli
from harita_app.models.ZiyaretFoto import ZiyaretFoto


@login_required(login_url="giris_view")
def harita_view(request):
    """Ana harita sayfasini yukler."""
    yaslilar = Yasli.objects.all().order_by("-id")
    toplam_sayi = yaslilar.count()
    yardim_bekleyenler_sayisi = sum(1 for kisi in yaslilar if kisi.color == "red")

    context = {
        "yaslilar": yaslilar,
        "toplam_sayi": toplam_sayi,
        "yardim_bekleyenler": yardim_bekleyenler_sayisi,
    }
    return render(request, "harita_app/index.html", context)


"""
@login_required(login_url="giris_view")
@require_POST
def yardim_kaydet_ajax_view(request):
    try:
        data = json.loads(request.body)
        yasli_id = data.get("yasli_id")

        yasli = get_object_or_404(Yasli, id=yasli_id)

        try:
            gonullu = request.user.gonullu
        except Gonullu.DoesNotExist:
            return JsonResponse({"success": False, "error": "Gonullu profiliniz tanimli degil!"}, status=403)

        Yardim.objects.create(
            gonullu=gonullu,
            yasli=yasli,
            yardim_tarihi=timezone.now(),
            aciklama="Harita uzerinden hizli ziyaret kaydi."
        )

        yasli.durum = "Ziyaret Edildi"
        yasli.son_ziyaret_tarihi = timezone.now().date()
        yasli.save()

        return JsonResponse({
            "success": True,
            "message": f"{yasli.ad_soyad} icin ziyaret kaydedildi.",
            "new_color": yasli.color,
            "new_badge": yasli.badge,
            "new_status": yasli.message,
            "new_date": yasli.son_ziyaret_tarihi.strftime("%d.%m.%Y")
        })
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)
"""


@login_required(login_url="giris_view")
def create_ziyaret(request, yasli_id):
    yasli = get_object_or_404(Yasli, id=yasli_id)

    if request.method == "POST":
        aciklama = request.POST.get("aciklama")
        images = request.FILES.getlist("images")

        if len(images) == 0:
            return JsonResponse({"error": "En az 1 fotograf yuklemelisiniz!"})

        if len(images) > 5:
            return JsonResponse({"error": "En fazla 5 fotograf yukleyebilirsiniz!"})

        gonullu = request.user.gonullu

        yardim = Yardim.objects.create(
            gonullu=gonullu,
            yasli=yasli,
            yardim_tarihi=timezone.now(),
            aciklama=aciklama,
        )

        for img in images:
            ZiyaretFoto.objects.create(
                yardim=yardim,
                image=img,
            )

        yasli.durum = "Ziyaret Edildi"
        yasli.son_ziyaret_tarihi = timezone.now().date()
        yasli.save()

        messages.success(request, "Ziyaretiniz başarıyla kaydedildi")
        return redirect("harita_view")

    return render(request, "harita_app/ziyaret.html", {"yasli": yasli})


@login_required(login_url="giris_view")
def search_yaslilar(request):
    """Arama cubugu icin canli filtreleme."""
    query = request.GET.get("q", "").strip()

    yaslilar = Yasli.objects.filter(
        models.Q(ad_soyad__icontains=query) | models.Q(adres__icontains=query)
    )

    data = []
    for kisi in yaslilar:
        data.append(
            {
                "id": kisi.id,
                "ad_soyad": kisi.ad_soyad,
                "enlem": float(kisi.enlem),
                "boylam": float(kisi.boylam),
                "adres": kisi.adres,
                "ihtiyac": kisi.ihtiyac,
                "telefon": kisi.telefon,
                "son_ziyaret_tarihi": kisi.son_ziyaret_tarihi.strftime("%d.%m.%Y")
                if kisi.son_ziyaret_tarihi
                else "Yok",
                "color": kisi.color,
                "badge": kisi.badge,
                "message": kisi.message,
                "renk": kisi.renk,
            }
        )
    return JsonResponse({"results": data})


def cikis_yap_view(request):
    logout(request)
    return redirect("giris_view")
