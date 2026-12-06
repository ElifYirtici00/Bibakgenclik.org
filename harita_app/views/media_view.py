from pathlib import PurePosixPath

from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from harita_app.models.Yardim import Yardim
from harita_app.models.ZiyaretFoto import ZiyaretFoto


@never_cache
@staff_member_required
@require_safe
def ziyaret_fotografi(request, name):
    if not request.user.has_perm("harita_app.view_yardim") and not request.user.has_perm("harita_app.change_yardim"):
        raise PermissionDenied

    if name.startswith("ziyaret_fotolari/"):
        if not request.user.has_perm("harita_app.view_ziyaretfoto") and not request.user.has_perm("harita_app.change_ziyaretfoto"):
            raise PermissionDenied
        field = ZiyaretFoto._meta.get_field("image")
    elif name.startswith("ziyaretler/"):
        field = Yardim._meta.get_field("fotograf")
    else:
        raise Http404

    if not field.model.objects.filter(**{field.name: name}).exists():
        raise Http404
    try:
        stream = field.storage.open(name, "rb")
    except (FileNotFoundError, IsADirectoryError):
        raise Http404 from None

    content_type = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }.get(PurePosixPath(name).suffix.lower())
    response = FileResponse(
        stream,
        filename=PurePosixPath(name).name,
        content_type=content_type or "application/octet-stream",
        as_attachment=content_type is None,
    )
    response.headers["Content-Security-Policy"] = "sandbox; default-src 'none'"
    return response
