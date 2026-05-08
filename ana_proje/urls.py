# -*- coding: utf-8 -*-
from django.contrib import admin
from django.urls import path
from harita_app.views.kayit_view import kayit_view
from harita_app.views.giris_view import giris_view
from harita_app.views.anasayfa_view import anasayfa_view
from harita_app.views.harita_view import (
    harita_view, 
    cikis_yap_view, 
    #yardim_kaydet_ajax_view, 
    search_yaslilar,
    create_ziyaret,
    ziyaret_istegi_olustur
)
from django.conf import settings # BU SATIRI EKLE
from django.conf.urls.static import static # BU SATIRI EKLE
urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Landing Page
    path('', anasayfa_view, name='anasayfa'), 
    
    # Auth
    path('giris/', giris_view, name='giris_view'),
    path('kayit/', kayit_view, name='kayit_view'),
    
    # Map and Functions
    path('harita/', harita_view, name='harita_view'),
    path('search-yaslilar/', search_yaslilar, name='search_yaslilar'),
    path('cikis/', cikis_yap_view, name='cikis_yap'),
    
    # Ziyaret Akış Süreçleri
    path('ziyaret-iste/<int:yasli_id>/', ziyaret_istegi_olustur, name='create_ziyaret_istegi'),
    path('create-ziyaret/<int:yasli_id>/', create_ziyaret, name='create_ziyaret'),
    #path url i belirtir , create_ziyaret sayfa açıldığında çalışacak fonksiyon , name ise başka yerlerde bu url'ye referans vermek için kullanılır
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    #bu if geliştrime aşmasına özel
