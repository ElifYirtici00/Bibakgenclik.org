# -*- coding: utf-8 -*-
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render

def giris_view(request):
    hata = None # Hata mesajini baslangicta bos tanimlayalim
    
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # KRITIK KONTROL: Kullanici onayli mi?
            if hasattr(user, 'gonullu'):
                if not user.gonullu.edevlet_onayli:
                    hata = "Hesabiniz henüz Sakarya Yardim Ekibi tarafindan onaylanmamistir. Lütfen e-postanizi kontrol ediniz."
                    return render(request, "harita_app/giris.html", {"hata": hata})
            
            # Eger onayliysa (veya admin ise) girisi yap
            login(request, user)
            return redirect("harita_view")
            
        else:
            # Sifre veya kullanici adi yanlissa
            hata = "Girdiginiz kullanici adi veya sifre hatali. Lütfen tekrar deneyin."
            return render(request, "harita_app/giris.html", {"hata": hata})

    return render(request, "harita_app/giris.html")