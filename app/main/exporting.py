from flask import abort, Response

from ..services.export import EXPORTERS, export
from ..stats import to_rows
from ..timeutil import utcnow


def export_response(fmt, tasks, owner_name):
    """Tạo response tải về file JSON / Excel / PDF."""
    if fmt not in EXPORTERS:
        abort(404)
    data, mime, ext = export(fmt, to_rows(tasks), owner_name)
    filename = f'tasks-{utcnow():%Y%m%d-%H%M}.{ext}'
    return Response(data, mimetype=mime, headers={'Content-Disposition': f'attachment; filename={filename}'})
