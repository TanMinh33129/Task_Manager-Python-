"""Xuất danh sách task ra JSON / Excel (openpyxl) / PDF (reportlab, font DejaVu hỗ trợ tiếng Việt)."""
import json
from io import BytesIO
from pathlib import Path

COLUMNS = [('id', 'ID', 6), ('title', 'Tiêu đề', 34), ('project', 'Dự án', 18), ('status', 'Trạng thái', 14),
           ('priority', 'Ưu tiên', 12), ('category', 'Danh mục', 14), ('tags', 'Tag', 16),
           ('deadline', 'Hạn chót', 17), ('overdue', 'Quá hạn', 9), ('creator', 'Người tạo', 16)]
FONT_DIR = Path(__file__).resolve().parent.parent / 'static' / 'fonts'


def to_json(rows, owner=''):
    return json.dumps({'owner': owner, 'count': len(rows), 'tasks': rows}, ensure_ascii=False, indent=2).encode('utf-8')


def to_xlsx(rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = 'Tasks'
    ws.append([label for _, label, _ in COLUMNS])
    for cell in ws[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='343A40')
    for r in rows:
        ws.append([_safe_cell(r[key]) for key, _, _ in COLUMNS])
    for i, (_, _, width) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = 'A2'
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _safe_cell(value):
    """Chống Excel formula injection: ô bắt đầu bằng = + - @ bị coi là công thức."""
    if isinstance(value, str) and value[:1] in ('=', '+', '-', '@'):
        return "'" + value
    return value


def to_pdf(rows, title='Danh sách công việc'):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    if 'DejaVu' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('DejaVu', str(FONT_DIR / 'DejaVuSans.ttf')))
        pdfmetrics.registerFont(TTFont('DejaVu-Bold', str(FONT_DIR / 'DejaVuSans-Bold.ttf')))
    cell = ParagraphStyle('cell', fontName='DejaVu', fontSize=7.5, leading=9.5)
    head = ParagraphStyle('head', parent=cell, fontName='DejaVu-Bold', textColor=colors.white)
    esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

    cols = [c for c in COLUMNS if c[0] in ('id', 'title', 'project', 'status', 'priority', 'category', 'deadline')]
    widths = [28, 230, 100, 70, 62, 80, 90]
    data = [[Paragraph(label, head) for _, label, _ in cols]]
    for r in rows:
        data.append([Paragraph(esc(r[key]), cell) for key, _, _ in cols])
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=28, bottomMargin=28,
                            title=title)
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#343a40')),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#adb5bd')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f1f3f5')]),
    ]))
    title_style = ParagraphStyle('t', fontName='DejaVu-Bold', fontSize=14, leading=18)
    doc.build([Paragraph(esc(title), title_style), Spacer(1, 8),
               Paragraph(f'Tổng cộng: {len(rows)} công việc', cell), Spacer(1, 6), table])
    return buf.getvalue()


EXPORTERS = {
    'json': ('application/json', 'json'),
    'xlsx': ('application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'xlsx'),
    'pdf': ('application/pdf', 'pdf'),
}


def export(fmt, rows, owner=''):
    """Trả về (bytes, mimetype, đuôi file)."""
    mime, ext = EXPORTERS[fmt]
    if fmt == 'json':
        data = to_json(rows, owner)
    elif fmt == 'xlsx':
        data = to_xlsx(rows)
    else:
        data = to_pdf(rows, f'Công việc của {owner}' if owner else 'Danh sách công việc')
    return data, mime, ext
