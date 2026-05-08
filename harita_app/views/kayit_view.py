# -*- coding: utf-8 -*-
from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.core.mail import send_mail
from django.conf import settings
from harita_app.models.Gonullu import Gonullu

def kayit_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        email = request.POST.get("email")
        tc_no = request.POST.get("tc_no", "").strip()
        motivasyon = request.POST.get("motivasyon")

        # HTML'den gelen maskeli telefonu temizliyoruz
        raw_tel = request.POST.get("telefon", "").strip()
        cleaned_tel = "".join(filter(str.isdigit, raw_tel))

        if len(cleaned_tel) > 13:
            cleaned_tel = cleaned_tel[-10:]
        elif len(cleaned_tel) == 10:
            cleaned_tel = "90" + cleaned_tel

# Kullanıcı adı kontrolü
        if User.objects.filter(username=username).exists():
            messages.error(request, "Bu kullanıcı adı zaten alınmış!")
            return render(request, "harita_app/kayit.html")

        try:
            # 1. Kullanıcıyı oluştur ve ANINDA AKTİF ET
            user = User.objects.create_user(username=username, password=password, email=email)
            user.is_active = True  # <--- Burayı True yaptık, artık onay beklemiyor.
            user.save()

            # 2. Gönüllü profilini otomatik oluştur
            # edevlet_onayli kısmını da True yapabiliriz ki direkt her yeri görebilsin
            yeni_gonullu = Gonullu.objects.create(
                user=user,
                tc_no=tc_no,
                telefon=cleaned_tel,
                motivasyon=motivasyon,
                edevlet_onayli=True # Kayıt olduğu an yetkili sayıyoruz
            )
# 3. YÖNETİCİYE BİLGİ MAİLİ (Sadece haber vermek için, onay için değil)
            subject = f"Yeni Gönüllü Kaydı: {username}"
            message = f"Yeni bir gönüllü sisteme kayıt oldu!\n\nKullanıcı: {username}\nTC: {tc_no}\nTel: {raw_tel}"

            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,
                ['bibakgonullu@gmail.com'],
                fail_silently=True,
            )

            # 4. Başarı mesajı ve GİRİŞ sayfasına yönlendirme
            messages.success(request, f"Kaydınız başarıyla tamamlandı, {username}! Giriş yapabilirsiniz.")
            return redirect("giris_view") # <--- bekleme.html yerine giriş sayfasına gönderiyoruz

        except Exception as e:
            if 'user' in locals():
                user.delete()
            messages.error(request, "Kayıt sırasında teknik bir hata oluştu.")

    return render(request, "harita_app/kayit.html")
