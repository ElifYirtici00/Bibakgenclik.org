# -*- coding: utf-8 -*-
from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.core.exceptions import ValidationError
from harita_app.models.Gonullu import Gonullu

def kayit_view(request):
    hata = None
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        email = request.POST.get("email")
        tc_no = request.POST.get("tc_no", "").strip()
        motivasyon = request.POST.get("motivasyon")
        
        raw_tel = request.POST.get("telefon", "").replace(" ", "").replace("(", "").replace(")", "").replace("-", "")
        if raw_tel.startswith("0"):
            telefon = "+90" + raw_tel[1:]
        elif not raw_tel.startswith("+90"):
            telefon = "+90" + raw_tel
        else:
            telefon = raw_tel

        if not (username and password and email and tc_no and telefon):
            hata = "Lutfen tum alanlari eksiksiz doldurun!"
        elif User.objects.filter(username=username).exists():
            hata = "Bu kullanici adi zaten alinmis!"
        else:
            try:
                user = User.objects.create_user(username=username, password=password, email=email)
                yeni_gonullu = Gonullu(
                    user=user, 
                    tc_no=tc_no, 
                    telefon=telefon, 
                    motivasyon=motivasyon,
                    edevlet_onayli=False
                )
                yeni_gonullu.full_clean() 
                yeni_gonullu.save()
                return render(request, "harita_app/bekleme.html", {"username": username})
            except ValidationError as e:
                if 'user' in locals(): user.delete()
                hata = "Format hatasi: TC veya Telefon gecersiz."
            except Exception as e:
                if 'user' in locals(): user.delete()
                hata = "Kayit sirasinda bir hata olustu."

    return render(request, "harita_app/kayit.html", {"hata": hata})