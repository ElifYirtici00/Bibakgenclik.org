from unittest.mock import patch

from PIL import Image

from django.contrib.auth.models import Permission, User
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from harita_app.models.Gonullu import Gonullu
from harita_app.models.Yardim import Yardim
from harita_app.models.Yasli import Yasli
from harita_app.models.ZiyaretFoto import ZiyaretFoto


TEST_IMAGE_BYTES = (
    b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00"
    b"\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00"
    b"\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x44\x01"
    b"\x00\x3b"
)


class BaseHaritaTestCase(TestCase):
    def create_user_with_profile(
        self,
        username="gonullu",
        password="test-sifre-123",
        email="gonullu@example.com",
        tc_no="10000000146",
        telefon="+905551112233",
        onayli=True,
    ):
        user = User.objects.create_user(username=username, password=password, email=email)
        gonullu = Gonullu.objects.create(
            user=user,
            tc_no=tc_no,
            telefon=telefon,
            motivasyon="Test motivasyonu",
            edevlet_onayli=onayli,
        )
        return user, gonullu

    def create_yasli(self, **kwargs):
        defaults = {
            "ad_soyad": "Sehri Amca",
            "adres": "Serdivan / Sakarya",
            "tc_no": None,
            "telefon": "05394802659",
            "ihtiyac": "Market yardimi",
            "enlem": 40.756,
            "boylam": 30.378,
            "son_ziyaret_tarihi": None,
        }
        defaults.update(kwargs)
        return Yasli.objects.create(**defaults)


class KayitViewTests(BaseHaritaTestCase):
    signup_data = {
        "username": "yeni_kullanici",
        "password": "guclu-sifre-123",
        "email": "yeni@example.com",
        "tc_no": "11111111110",
        "telefon": "0555 444 33 22",
        "motivasyon": "Gonullu olmak istiyorum",
    }

    def test_kayit_yeni_gonullu_olusturur_ve_bekleme_sayfasini_gosterir(self):
        response = self.client.post(
            reverse("kayit_view"),
            self.signup_data,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "harita_app/bekleme.html")

        gonullu = Gonullu.objects.get(user__username="yeni_kullanici")
        self.assertEqual(gonullu.telefon, "+905554443322")
        self.assertFalse(gonullu.edevlet_onayli)

    @override_settings(VOLUNTEER_APPROVAL_REQUIRED=False)
    def test_gelistirmede_kayit_sonrasi_giris_yapilabilir(self):
        response = self.client.post(reverse("kayit_view"), self.signup_data, follow=True)
        self.assertContains(response, "Kaydınız başarıyla tamamlandı")
        self.assertTrue(Gonullu.objects.get().edevlet_onayli)


class GirisViewTests(BaseHaritaTestCase):
    def test_onaysiz_gonullu_haritaya_giremez(self):
        self.create_user_with_profile(onayli=False)

        response = self.client.post(
            reverse("giris_view"),
            {"username": "gonullu", "password": "test-sifre-123"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "onay")

    def test_onayli_gonullu_haritaya_yonlendirilir(self):
        self.create_user_with_profile(onayli=True)

        response = self.client.post(
            reverse("giris_view"),
            {"username": "gonullu", "password": "test-sifre-123"},
        )

        self.assertRedirects(response, reverse("harita_view"))


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OnayMailiSignalTests(BaseHaritaTestCase):
    def test_mail_sadece_ilk_onayda_gonderilir(self):
        user, gonullu = self.create_user_with_profile(onayli=False)

        gonullu.edevlet_onayli = True
        with self.captureOnCommitCallbacks(execute=True):
            gonullu.save()

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [user.email])
        self.assertIn("Başvurunuz Onaylandı", mail.outbox[0].subject)

        gonullu.telefon = "+905551119999"
        with self.captureOnCommitCallbacks(execute=True):
            gonullu.save(update_fields=["telefon"])

        self.assertEqual(len(mail.outbox), 1)


class SearchYaslilarTests(BaseHaritaTestCase):
    def test_search_yaslilar_filtrelenmis_veri_doner(self):
        user, _ = self.create_user_with_profile(onayli=True)
        self.create_yasli(ad_soyad="Zeliha Teyze", adres="Korucuk Mahallesi", ihtiyac="Temizlik")
        self.create_yasli(ad_soyad="Cafer Cakir", adres="Adapazari", ihtiyac="Ilac")
        self.client.force_login(user)

        private_query = self.client.get(reverse("search_yaslilar"), {"q": "Korucuk"})
        self.assertEqual(private_query.json()["results"], [])
        response = self.client.get(reverse("search_yaslilar"), {"q": "Zeliha"})

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        data = response.json()["results"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["ad_soyad"], "Zeliha Teyze")
        self.assertEqual(data[0]["ihtiyac"], "Temizlik")
        self.assertEqual((data[0]["enlem"], data[0]["boylam"]), (40.76, 30.38))
        self.assertFalse({"adres", "telefon", "tc_no"} & data[0].keys())


class CreateZiyaretTests(BaseHaritaTestCase):
    def test_create_ziyaret_fotograf_ve_yardim_kaydi_olusturur(self):
        user, gonullu = self.create_user_with_profile(onayli=True)
        yasli = self.create_yasli()
        Yardim.objects.create(gonullu=gonullu, yasli=yasli)
        self.client.force_login(user)

        image = SimpleUploadedFile("test.gif", TEST_IMAGE_BYTES, content_type="image/gif")

        response = self.client.post(
            reverse("create_ziyaret", args=[yasli.id]),
            {"aciklama": "Ziyaret gerceklesti", "images": [image]},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Yardim.objects.count(), 1)
        self.assertEqual(ZiyaretFoto.objects.count(), 1)
        yardim = Yardim.objects.get()
        self.assertEqual(yardim.hisler, "Ziyaret gerceklesti")
        self.assertEqual(yardim.durum, "tamamlandi")
        with ZiyaretFoto.objects.get().image.open("rb") as uploaded, Image.open(uploaded) as converted:
            self.assertEqual(converted.format, "JPEG")
            self.assertFalse(converted.getexif())

        yasli.refresh_from_db()
        self.assertEqual(yasli.son_ziyaret_tarihi, timezone.localdate())
        self.assertContains(response, "başarıyla")

    def test_create_ziyaret_fotografsiz_istegi_reddeder(self):
        user, gonullu = self.create_user_with_profile(onayli=True)
        yasli = self.create_yasli()
        yardim = Yardim.objects.create(gonullu=gonullu, yasli=yasli)
        self.client.force_login(user)

        response = self.client.post(
            reverse("create_ziyaret", args=[yasli.id]),
            {"aciklama": "Fotograf yok"},
        )

        self.assertContains(response, "1 ile 5 arasında fotoğraf", status_code=400)
        yardim.refresh_from_db()
        self.assertEqual(yardim.durum, "istek_atildi")
        self.assertFalse(ZiyaretFoto.objects.exists())


class YasliModelTests(BaseHaritaTestCase):
    def test_yasli_renk_ve_mesaj_hesabi_beklenen_gibi_calisir(self):
        hic_ziyaret_edilmemis = self.create_yasli(ad_soyad="Bir", tc_no="11111111110")
        yeni_ziyaret = self.create_yasli(
            ad_soyad="Iki",
            tc_no="10000000146",
            son_ziyaret_tarihi=timezone.localdate(),
        )

        self.assertEqual(hic_ziyaret_edilmemis.color, "red")
        self.assertEqual(hic_ziyaret_edilmemis.message, "Ziyaret Bekleniyor")
        self.assertEqual(yeni_ziyaret.color, "green")
        self.assertEqual(yeni_ziyaret.badge, "badge-success")


class GuvenlikTestleri(BaseHaritaTestCase):
    def test_onay_kaldirilinca_acik_oturum_haritaya_erismez(self):
        user, gonullu = self.create_user_with_profile()
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("harita_view")).status_code, 200)
        gonullu.edevlet_onayli = False
        gonullu.save(update_fields=["edevlet_onayli"])
        for name in ("harita_view", "search_yaslilar"):
            self.assertRedirects(self.client.get(reverse(name)), f"{reverse('giris_view')}?next={reverse(name)}")

    def test_profilsiz_kullanici_haritaya_erismez(self):
        user = User.objects.create_user(username="profilsiz")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("harita_view")).status_code, 302)

    def test_personel_harita_icin_yasli_izni_gerektirir(self):
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(reverse("harita_view")).status_code, 302)
        staff.user_permissions.add(Permission.objects.get(codename="view_yasli"))
        self.assertEqual(self.client.get(reverse("harita_view")).status_code, 200)

    def test_istek_ve_cikis_post_ve_csrf_gerektirir(self):
        user, _ = self.create_user_with_profile()
        yasli = self.create_yasli()
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        request_url = reverse("create_ziyaret_istegi", args=[yasli.id])
        logout_url = reverse("cikis_yap")
        for url in (request_url, logout_url):
            self.assertEqual(client.get(url).status_code, 405)
            self.assertEqual(client.post(url).status_code, 403)

        client.get(reverse("harita_view"))
        csrf_token = client.cookies["csrftoken"].value
        for _ in range(2):
            self.assertRedirects(client.post(request_url, {"csrfmiddlewaretoken": csrf_token}), reverse("harita_view"))
        self.assertEqual(Yardim.objects.count(), 1)
        self.assertRedirects(client.post(logout_url, {"csrfmiddlewaretoken": csrf_token}), reverse("giris_view"))

    def test_gonullu_baska_gonullunun_ziyaretini_tamamlayamaz(self):
        user, _ = self.create_user_with_profile()
        _, other = self.create_user_with_profile(username="diger", tc_no="11111111110")
        yasli = self.create_yasli()
        yardim = Yardim.objects.create(gonullu=other, yasli=yasli)
        self.client.force_login(user)

        url = reverse("create_ziyaret", args=[yasli.id])
        self.assertRedirects(self.client.get(url), reverse("harita_view"))
        self.assertRedirects(self.client.post(url, {"aciklama": "Test"}), reverse("harita_view"))
        yardim.refresh_from_db()
        self.assertEqual(yardim.durum, "istek_atildi")

    def test_gecersiz_fotograf_ziyaret_degisikligi_yapmaz(self):
        user, gonullu = self.create_user_with_profile()
        yasli = self.create_yasli()
        yardim = Yardim.objects.create(gonullu=gonullu, yasli=yasli)
        self.client.force_login(user)
        image = SimpleUploadedFile("gecersiz.jpg", b"not an image", content_type="image/jpeg")
        response = self.client.post(
            reverse("create_ziyaret", args=[yasli.id]),
            {"aciklama": "Bir açıklama", "images": [image]},
        )
        self.assertEqual(response.status_code, 400)
        yardim.refresh_from_db()
        self.assertEqual(yardim.durum, "istek_atildi")
        self.assertFalse(ZiyaretFoto.objects.exists())

    def test_fotograf_kayit_hatasinda_veri_ve_dosya_geri_alinir(self):
        user, gonullu = self.create_user_with_profile()
        yasli = self.create_yasli()
        yardim = Yardim.objects.create(gonullu=gonullu, yasli=yasli)
        self.client.force_login(user)
        image = SimpleUploadedFile("ornek.gif", TEST_IMAGE_BYTES, content_type="image/gif")
        storage = ZiyaretFoto._meta.get_field("image").storage
        with patch.object(ZiyaretFoto, "save", side_effect=RuntimeError("synthetic failure")):
            with patch.object(storage, "delete", wraps=storage.delete) as cleanup:
                with self.assertRaises(RuntimeError):
                    self.client.post(
                        reverse("create_ziyaret", args=[yasli.id]),
                        {"aciklama": "Bir açıklama", "images": [image]},
                    )
                cleanup.assert_called_once()
                self.assertFalse(storage.exists(cleanup.call_args.args[0]))
        yardim.refresh_from_db()
        self.assertEqual(yardim.durum, "istek_atildi")

    def test_fotograf_yalnizca_yetkili_personele_sunulur(self):
        user, gonullu = self.create_user_with_profile()
        yasli = self.create_yasli()
        yardim = Yardim.objects.create(gonullu=gonullu, yasli=yasli)
        photo = ZiyaretFoto.objects.create(yardim=yardim, image=ContentFile(TEST_IMAGE_BYTES, "test.gif"))
        self.assertEqual(self.client.get(photo.image.url).status_code, 302)
        self.client.force_login(user)
        self.assertEqual(self.client.get(photo.image.url).status_code, 302)
        staff = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(photo.image.url).status_code, 403)
        staff.user_permissions.add(*Permission.objects.filter(codename__in=["view_yardim", "view_ziyaretfoto"]))
        response = self.client.get(photo.image.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "image/gif")
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(b"".join(response.streaming_content), TEST_IMAGE_BYTES)

    def test_kayit_gecersiz_kimlik_ile_yarim_kullanici_olusturmaz(self):
        response = self.client.post(
            reverse("kayit_view"),
            {
                "username": "yeni",
                "email": "yeni@example.invalid",
                "password": "saglam-bir-sifre",
                "tc_no": "1234567890a",
                "telefon": "05551234567",
                "motivasyon": "Gönüllü olmak istiyorum",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="yeni").exists())
        self.assertContains(response, "11 haneli")

    def test_harita_verisi_script_etiketini_guvenli_kodlar(self):
        user, _ = self.create_user_with_profile()
        self.create_yasli(ad_soyad="</script><b>Deneme</b>")
        self.client.force_login(user)
        response = self.client.get(reverse("harita_view"))
        self.assertContains(response, r"\u003C/script\u003E")
        self.assertNotContains(response, "</script><b>Deneme</b>")

    def test_csp_script_nonce_her_istekte_yenilenir(self):
        url = reverse("anasayfa")
        first = self.client.get(url)
        second = self.client.get(url)
        policy = first.headers["Content-Security-Policy"]
        nonce = policy.split("'nonce-", 1)[1].split("'", 1)[0]
        self.assertContains(first, f'<script nonce="{nonce}">')
        self.assertNotIn("unsafe-inline", policy.split("script-src ", 1)[1].split(";", 1)[0])
        self.assertNotIn(nonce, second.headers["Content-Security-Policy"])

    def test_gecmis_tamamlanmis_ziyaret_son_ziyareti_geri_almaz(self):
        _, gonullu = self.create_user_with_profile()
        yasli = self.create_yasli(son_ziyaret_tarihi=timezone.localdate())
        yardim = Yardim.objects.create(gonullu=gonullu, yasli=yasli, durum="tamamlandi")
        yardim.yardim_tarihi = timezone.now() - timezone.timedelta(days=5)
        yardim.save(update_fields=["yardim_tarihi"])
        yasli.refresh_from_db()
        self.assertEqual(yasli.son_ziyaret_tarihi, timezone.localdate())
