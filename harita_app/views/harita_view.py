# -*- coding: utf-8 -*-
import json
from django.db import models  # BU SATIR EKSİKTİ, EKLENDİ
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib import messages

from harita_app.models.Yardim import Yardim
from harita_app.models.Yasli import Yasli
from harita_app.models.Gonullu import Gonullu
from harita_app.models.ZiyaretFoto import ZiyaretFoto

@login_required(login_url="giris_view")
def harita_view(request):
    """Ana harita sayfasını yükler"""
    yaslilar = Yasli.objects.all().order_by("-id")
    toplam_sayi = yaslilar.count()
    
    # Yardım bekleyenleri (kırmızı olanları) sayıyoruz
    yardim_bekleyenler_sayisi = sum(1 for k in yaslilar if k.color == "red")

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
    """"""
    try:
        data = json.loads(request.body)
        yasli_id = data.get("yasli_id")
        
        yasli = get_object_or_404(Yasli, id=yasli_id)
        
        # user.gonullu ilişkisini güvenli şekilde alıyoruz
        try:
            gonullu = request.user.gonullu
        except Gonullu.DoesNotExist:
            return JsonResponse({"success": False, "error": "Gönüllü profiliniz tanımlı değil!"}, status=403)

        # 1. Yardım kaydı oluştur
        Yardim.objects.create(
            gonullu=gonullu,
            yasli=yasli,
            yardim_tarihi=timezone.now(),
            aciklama="Harita üzerinden hızlı ziyaret kaydı."
        )

        # 2. Yaşlı bilgilerini güncelle (Property'ler buna göre değişecek)
        yasli.durum = "Ziyaret Edildi"
        yasli.son_ziyaret_tarihi = timezone.now().date()
        yasli.save()

        # 3. Yanıt gönder
        return JsonResponse({
            "success": True,
            "message": f"{yasli.ad_soyad} için ziyaret kaydedildi.",
            "new_color": yasli.color,
            "new_badge": yasli.badge,
            "new_status": yasli.message,
            "new_date": yasli.son_ziyaret_tarihi.strftime("%d.%m.%Y")
        })

    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500) """

@login_required(login_url="giris_view")
def create_ziyaret(request, yasli_id):
    yasli = get_object_or_404(Yasli, id=yasli_id)

    if request.method == "POST":
        aciklama = request.POST.get("aciklama")
        images = request.FILES.getlist("images")

        if len(images) == 0:
            return JsonResponse({"error": "En az 1 fotoğraf yüklemelisiniz!"})

        if len(images) > 5:
            return JsonResponse({"error": "En fazla 5 fotoğraf yükleyebilirsiniz!"})

        gonullu = request.user.gonullu

        # Yardım kaydı oluştur
        yardim = Yardim.objects.create(
            gonullu=gonullu,
            yasli=yasli,
            yardim_tarihi=timezone.now(),
            aciklama=aciklama
        )

        # Fotoğrafları kaydet
        for img in images:
            ZiyaretFoto.objects.create(
                yardim=yardim,
                image=img
            )

        # Yaşlı güncelle
        yasli.durum = "Ziyaret Edildi"
        yasli.son_ziyaret_tarihi = timezone.now().date()
        yasli.save()
        messages.success(request, 'Ziyaret kaydınız başarıyla oluşturuldu!')
        return redirect("harita_view")

    return render(request,"harita_app/ziyaret.html", {"yasli": yasli})

@login_required(login_url="giris_view")
def search_yaslilar(request):
    """Arama çubuğu için canlı filtreleme"""
    query = request.GET.get('q', '').strip()
    
    # İsim veya adreste arama yapar
    yaslilar = Yasli.objects.filter(
        models.Q(ad_soyad__icontains=query) | models.Q(adres__icontains=query)
    )
    
    data = []
    for k in yaslilar:
        data.append({
            "id": k.id,
            "ad_soyad": k.ad_soyad,
            "enlem": float(k.enlem),
            "boylam": float(k.boylam),
            "adres": k.adres,
            "telefon": k.telefon,
            "son_ziyaret_tarihi": k.son_ziyaret_tarihi.strftime('%d.%m.%Y') if k.son_ziyaret_tarihi else "Yok",
            "color": k.color,
            "badge": k.badge,
            "message": k.message,
            "renk": k.renk
        })
    return JsonResponse({"results": data})

def cikis_yap_view(request):
    logout(request)
    return redirect("giris_view")