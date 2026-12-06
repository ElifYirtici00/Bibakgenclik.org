from django.contrib.auth import authenticate, login
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .harita_view import harita_erisimli


@sensitive_post_parameters("password")
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def giris_view(request):
    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )
        if user is None:
            hata = "Girdiğiniz kullanıcı adı veya şifre hatalı. Lütfen tekrar deneyin."
        elif not user.is_staff and not harita_erisimli(user):
            hata = "Hesabınız henüz onaylanmamıştır. Lütfen e-postanızı kontrol ediniz."
        else:
            login(request, user)
            return redirect("harita_view" if harita_erisimli(user) else "admin:index")
        return render(request, "harita_app/giris.html", {"hata": hata})

    return render(request, "harita_app/giris.html")
