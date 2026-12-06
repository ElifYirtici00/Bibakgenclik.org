from django.contrib import admin
from django.urls import path

from harita_app.views.anasayfa_view import anasayfa_view
from harita_app.views.giris_view import giris_view
from harita_app.views.harita_view import (
    cikis_yap_view,
    create_ziyaret,
    harita_view,
    search_yaslilar,
    ziyaret_istegi_olustur,
)
from harita_app.views.kayit_view import kayit_view
from harita_app.views.media_view import ziyaret_fotografi

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", anasayfa_view, name="anasayfa"),
    path("giris/", giris_view, name="giris_view"),
    path("kayit/", kayit_view, name="kayit_view"),
    path("harita/", harita_view, name="harita_view"),
    path("search-yaslilar/", search_yaslilar, name="search_yaslilar"),
    path("cikis/", cikis_yap_view, name="cikis_yap"),
    path("ziyaret-iste/<int:yasli_id>/", ziyaret_istegi_olustur, name="create_ziyaret_istegi"),
    path("create-ziyaret/<int:yasli_id>/", create_ziyaret, name="create_ziyaret"),
    path("media/<path:name>", ziyaret_fotografi, name="ziyaret_fotografi"),
]
