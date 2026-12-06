# -*- coding: utf-8 -*-
from django.core.exceptions import ValidationError

def validate_tckn(value):
    if value is None or str(value).strip() == "":
        return
    value = str(value)

    if len(value) != 11 or not (value.isascii() and value.isdigit()):
        raise ValidationError("TC Kimlik No 11 haneli olmalidir.")

    if value[0] == "0":
        raise ValidationError("TC Kimlik No 0 ile baslayamaz.")

    digits = [int(d) for d in value]

    odd_sum = sum(digits[0:9:2])
    even_sum = sum(digits[1:8:2])

    if ((odd_sum * 7 - even_sum) % 10) != digits[9]:
        raise ValidationError("Gecersiz TC Kimlik No.")

    if (sum(digits[:10]) % 10) != digits[10]:
        raise ValidationError("Gecersiz TC Kimlik No.")
