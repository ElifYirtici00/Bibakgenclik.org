from io import BytesIO
from uuid import uuid4

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

from .models.Gonullu import Gonullu
from .validators import validate_tckn


class KayitForm(forms.ModelForm):
    email = forms.EmailField(max_length=254)
    password = forms.CharField(strip=False, max_length=128)
    tc_no = forms.CharField(max_length=11, validators=[validate_tckn])
    telefon = forms.CharField(max_length=32)
    motivasyon = forms.CharField(max_length=5000)

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_tc_no(self):
        tc_no = self.cleaned_data["tc_no"]
        if Gonullu.objects.filter(tc_no=tc_no).exists():
            raise forms.ValidationError("Bu T.C. Kimlik No zaten kayıtlı.")
        return tc_no

    def clean_telefon(self):
        telefon = self.cleaned_data["telefon"]
        if any(char not in "0123456789+ ()-" for char in telefon):
            raise forms.ValidationError("Geçerli bir telefon numarası giriniz.")
        digits = "".join(char for char in telefon if char.isascii() and char.isdigit())
        if len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) == 10:
            digits = "90" + digits
        if len(digits) != 12 or not digits.startswith("90"):
            raise forms.ValidationError("Geçerli bir telefon numarası giriniz.")
        return "+" + digits

    def _post_clean(self):
        super()._post_clean()
        if password := self.cleaned_data.get("password"):
            try:
                validate_password(password, self.instance)
            except forms.ValidationError as error:
                self.add_error("password", error)


class ZiyaretForm(forms.Form):
    aciklama = forms.CharField(max_length=5000)


def temiz_ziyaret_fotografi(upload):
    if upload.size > 5 * 1024 * 1024:
        raise forms.ValidationError("Her fotoğraf en fazla 5 MB olabilir.")
    try:
        with Image.open(upload, formats=("JPEG", "PNG", "GIF", "WEBP", "BMP", "TIFF")) as original:
            if original.width * original.height > 12_000_000:
                raise forms.ValidationError("Fotoğraf en fazla 12 megapiksel olabilir.")
            oriented = ImageOps.exif_transpose(original)
            rgba = oriented.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
            output = BytesIO()
            image.save(output, format="JPEG", quality=85)
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise forms.ValidationError("Geçerli bir fotoğraf yükleyiniz.") from None
    return ContentFile(output.getvalue(), name=f"{uuid4().hex}.jpg")
