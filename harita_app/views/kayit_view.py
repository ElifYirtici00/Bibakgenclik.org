# -*- coding: utf-8 -*-
from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.core.exceptions import ValidationError
from harita_app.models.Gonullu import Gonullu

def kayit_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        email = request.POST.get("email")
        tc_no = request.POST.get("tc_no", "").strip()
        motivasyon = request.POST.get("motivasyon")
        
        # Telefon formatlama
        raw_tel = request.POST.get("telefon", "").replace(" ", "").replace("(", "").replace(")", "").replace("-", "")
        if raw_tel.startswith("0"):
            telefon = "+90" + raw_tel[1:]
        elif not raw_tel.startswith("+90") and raw_tel != "":
            telefon = "+90" + raw_tel
        else:
            telefon = raw_tel

        # Eksik alan kontrolü
        if not (username and password and email and tc_no and telefon):
            messages.error(request, "Lütfen tüm alanları eksiksiz doldurun!")
        elif User.objects.filter(username=username).exists():
            messages.error(request, "Bu kullanıcı adı zaten alınmış!")
        else:
            try:
                # Kullanıcı oluşturma
                user = User.objects.create_user(username=username, password=password, email=email)
                
                # Gönüllü oluşturma
                yeni_gonullu = Gonullu(
                    user=user, 
                    tc_no=tc_no, 
                    telefon=telefon, 
                    motivasyon=motivasyon,
                    edevlet_onayli=False # Admin onaylayana kadar False
                )
                yeni_gonullu.full_clean() 
                yeni_gonullu.save()

                # BAŞARI MESAJI
                messages.success(request, f"Başvurunuz başarıyla alınmıştır, {username}! Admin onayından sonra giriş yapabilirsiniz.")
                
                # bekleme.html'e yönlendiriyoruz
                return render(request, "harita_app/bekleme.html", {"username": username})

            except ValidationError:
                if 'user' in locals(): user.delete()
                messages.error(request, "Format hatası: TC veya Telefon geçersiz.")
            except Exception as e:
                if 'user' in locals(): user.delete()
                messages.error(request, "Kayıt sırasında teknik bir hata oluştu.")

    # GET durumunda veya hata durumunda formu tekrar yükle
    return render(request, "harita_app/kayit.html")
