from datetime import date

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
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
    def test_kayit_yeni_gonullu_olusturur_ve_bekleme_sayfasini_gosterir(self):
        response = self.client.post(
            reverse("kayit_view"),
            {
                "username": "yeni_kullanici",
                "password": "guclu-sifre-123",
                "email": "yeni@example.com",
                "tc_no": "11111111110",
                "telefon": "0555 444 33 22",
                "motivasyon": "Gonullu olmak istiyorum",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "harita_app/bekleme.html")

        gonullu = Gonullu.objects.get(user__username="yeni_kullanici")
        self.assertEqual(gonullu.telefon, "+905554443322")
        self.assertFalse(gonullu.edevlet_onayli)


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
        gonullu.save()

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [user.email])
        self.assertIn("Başvurunuz Onaylandı", mail.outbox[0].subject)

        gonullu.telefon = "+905551119999"
        gonullu.save()

        self.assertEqual(len(mail.outbox), 1)


class SearchYaslilarTests(BaseHaritaTestCase):
    def test_search_yaslilar_filtrelenmis_veri_doner(self):
        user, _ = self.create_user_with_profile(onayli=True)
        self.create_yasli(ad_soyad="Zeliha Teyze", adres="Korucuk Mahallesi", ihtiyac="Temizlik")
        self.create_yasli(ad_soyad="Cafer Cakir", adres="Adapazari", ihtiyac="Ilac")
        self.client.force_login(user)

        response = self.client.get(reverse("search_yaslilar"), {"q": "Korucuk"})

        self.assertEqual(response.status_code, 200)
        data = response.json()["results"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["ad_soyad"], "Zeliha Teyze")
        self.assertEqual(data[0]["ihtiyac"], "Temizlik")


class CreateZiyaretTests(BaseHaritaTestCase):
    def test_create_ziyaret_fotograf_ve_yardim_kaydi_olusturur(self):
        user, _ = self.create_user_with_profile(onayli=True)
        yasli = self.create_yasli()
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

        yasli.refresh_from_db()
        self.assertEqual(yasli.son_ziyaret_tarihi, timezone.now().date())
        self.assertContains(response, "başarıyla")

    def test_create_ziyaret_fotografsiz_istegi_reddeder(self):
        user, _ = self.create_user_with_profile(onayli=True)
        yasli = self.create_yasli()
        self.client.force_login(user)

        response = self.client.post(
            reverse("create_ziyaret", args=[yasli.id]),
            {"aciklama": "Fotograf yok"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(
            response.content,
            {"error": "En az 1 fotograf yuklemelisiniz!"},
        )
        self.assertEqual(Yardim.objects.count(), 0)


class YasliModelTests(BaseHaritaTestCase):
    def test_yasli_renk_ve_mesaj_hesabi_beklenen_gibi_calisir(self):
        hic_ziyaret_edilmemis = self.create_yasli(ad_soyad="Bir", tc_no="11111111110")
        yeni_ziyaret = self.create_yasli(
            ad_soyad="Iki",
            tc_no="10000000146",
            son_ziyaret_tarihi=date.today(),
        )

        self.assertEqual(hic_ziyaret_edilmemis.color, "red")
        self.assertEqual(hic_ziyaret_edilmemis.message, "Ziyaret Bekleniyor")
        self.assertEqual(yeni_ziyaret.color, "green")
        self.assertEqual(yeni_ziyaret.badge, "badge-success")
