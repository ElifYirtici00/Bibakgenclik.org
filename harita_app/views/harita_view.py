# -*- coding: utf-8 -*-
import json
from django.db import models
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings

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

    # Giriş yapan gönüllünün mevcut (tamamlanmamış) ziyaret isteklerini alalım
    # Bu bilgi haritada hangi butonun görüneceğini seçmemize yardım edecek
    aktif_istekler = Yardim.objects.filter(gonullu__user=request.user, durum='istek_atildi').values_list('yasli_id', flat=True)

    context = {
        "yaslilar": yaslilar,
        "toplam_sayi": toplam_sayi,
        "yardim_bekleyenler": yardim_bekleyenler_sayisi,
        "aktif_istekler": list(aktif_istekler),
    }
    return render(request, "harita_app/index.html", context)

@login_required(login_url="giris_view")
def ziyaret_istegi_olustur(request, yasli_id):
    """Gönüllü 'Ziyaret İsteği Gönder' dediğinde çalışır."""
    yasli = get_object_or_404(Yasli, id=yasli_id)
    gonullu = get_object_or_404(Gonullu, user=request.user)

    # Zaten bir isteği varsa tekrar oluşturma
    mevcut_istek = Yardim.objects.filter(yasli=yasli, gonullu=gonullu, durum='istek_atildi').exists()
    
    if not mevcut_istek:
        # 1. İstek Kaydını Oluştur
        Yardim.objects.create(
            gonullu=gonullu,
            yasli=yasli,
            durum='istek_atildi',
            yardim_tarihi=timezone.now()
        )

# 2. Yöneticiye (Sana) Mail Gönder
        konu = f"📢 bi'BAK: Yeni Ziyaret İsteği ({yasli.ad_soyad})"
        
        # Gönüllü ismini güvenli bir şekilde alalım
        gonullu_isim = gonullu.user.get_full_name() or gonullu.user.username
        
        mesaj = f"""
Merhaba bi'BAK Ekibi,

Yeni bir ziyaret isteği oluşturuldu!

Yaşlı: {yasli.ad_soyad}
Gönüllü: {gonullu_isim}
Telefon: {getattr(gonullu, 'telefon', 'Belirtilmemiş')}

Lütfen gönüllü ile iletişime geçerek süreci organize edin.
        """
        
        try:
            from django.core.mail import send_mail
            send_mail(konu, mesaj, settings.EMAIL_HOST_USER, ['bibakziyaret@gmail.com'])
        except Exception as e:
            print(f"Mail gönderme hatası: {e}")
            pass # Mail gitmese de kayıt oluşsun

        messages.success(request, "Ziyaret isteğiniz alındı! Ekibimiz sizinle iletişime geçecek.")
    else:
        messages.warning(request, "Bu yaşlımız için zaten bekleyen bir isteğiniz bulunuyor.")

    return redirect("harita_view")
@login_required(login_url="giris_view")
def create_ziyaret(request, yasli_id):
    """Ziyaret tamamlandığında (fotoğraf ve hislerle) çalışır."""
    yasli = get_object_or_404(Yasli, id=yasli_id)
    # Mevcut isteği bulalım
    yardim = Yardim.objects.filter(yasli=yasli, gonullu__user=request.user, durum='istek_atildi').last()

    if request.method == "POST":
        hisler = request.POST.get("hisler") # HTML'deki textarea adı 'hisler' olmalı
        images = request.FILES.getlist("images")

        if not yardim:
            return JsonResponse({"error": "Önce ziyaret isteği oluşturmalısınız!"})

        # Yardim kaydını güncelle
        yardim.hisler = hisler
        yardim.durum = 'tamamlandi'
        yardim.yardim_tarihi = timezone.now()
        yardim.save()

        # Fotoğrafları kaydet
        for img in images:
            ZiyaretFoto.objects.create(yardim=yardim, image=img)

        # Yaşlı bilgisini güncelle
        yasli.durum = "Ziyaret Edildi"
        yasli.son_ziyaret_tarihi = timezone.now().date()
        yasli.save()

        # 3. Gönüllüye Teşekkür Maili Gönder
        konu_tesekkur = "💚 İyi ki Varsın! Ziyaretin İçin Teşekkürler"
        mesaj_tesekkur = f"""
Merhaba {yardim.gonullu.ad},

Bugün {yasli.ad_soyad} isimli yaşlımızı ziyaret ederek harika bir iyilik yaptın. 
Paylaştığın hislerin ve fotoğraflar bizim için çok değerli. 

İyi ki bi'BAK gönüllüsü oldun! Yeni ziyaretlerde görüşmek üzere.
        """
        try:
            send_mail(konu_tesekkur, mesaj_tesekkur, settings.EMAIL_HOST_USER, [request.user.email])
        except:
            pass

        messages.success(request, "Ziyaretiniz başarıyla tamamlandı ve teşekkür mesajınız gönderildi!")
        return redirect("harita_view")

    return render(request, "harita_app/ziyaret.html", {"yasli": yasli, "yardim": yardim})

@login_required(login_url="giris_view")
def search_yaslilar(request):
    """Arama cubugu icin canli filtreleme (GÜVENLİ HALİ)."""
    query = request.GET.get("q", "").strip()
    yaslilar = Yasli.objects.filter(models.Q(ad_soyad__icontains=query)) # Adres ve Telefonu aramadan çıkardık

    data = []
    for kisi in yaslilar:
        data.append({
            "id": kisi.id,
            "ad_soyad": kisi.ad_soyad,
            "enlem": float(kisi.enlem),
            "boylam": float(kisi.boylam),
            "ihtiyac": kisi.ihtiyac,
            "son_ziyaret_tarihi": kisi.son_ziyaret_tarihi.strftime("%d.%m.%Y") if kisi.son_ziyaret_tarihi else "Yok",
            "color": kisi.color,
            "badge": kisi.badge,
            "message": kisi.message,
            "renk": kisi.renk,
        })
    return JsonResponse({"results": data})

def cikis_yap_view(request):
    logout(request)
    return redirect("giris_view")
