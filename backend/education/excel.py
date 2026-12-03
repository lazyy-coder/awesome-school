import re
from tempfile import SpooledTemporaryFile

from django.http import FileResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font

HEADERS = ("신청 번호", "교육", "이름", "이메일", "연락 가능일", "신청 상태")
INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def text_cell(sheet, value):
    cell = WriteOnlyCell(sheet, value=INVALID_XML.sub("�", value))
    # Applicant text beginning with '=' must stay text when the file is opened.
    cell.data_type = "s"
    return cell


def new_sheet(workbook):
    sheet = workbook.create_sheet("교육 신청")
    sheet.freeze_panes = "A2"
    for column, width in zip("ABCDEF", (15, 32, 18, 36, 16, 14)):
        sheet.column_dimensions[column].width = width
    headers = [text_cell(sheet, title) for title in HEADERS]
    for cell in headers:
        cell.font = Font(bold=True)
    sheet.append(headers)
    return sheet


def application_workbook(applications, school_slug):
    workbook = Workbook(write_only=True)
    sheet = new_sheet(workbook)
    for index, item in enumerate(applications.iterator(chunk_size=1000)):
        if index and index % 1_048_575 == 0:  # Excel reserves one row here for headings.
            sheet = new_sheet(workbook)
        day = WriteOnlyCell(sheet, value=item.contact_date)
        day.number_format = "yyyy-mm-dd"
        sheet.append([item.pk, text_cell(sheet, item.course.title), text_cell(sheet, item.name),
                      text_cell(sheet, item.email), day, text_cell(sheet, item.get_status_display())])

    output = SpooledTemporaryFile(max_size=2 * 1024 * 1024)
    try:
        workbook.save(output)
        output.seek(0)
        return FileResponse(output, as_attachment=True, content_type=XLSX_TYPE,
                            filename=f"{school_slug}-applications-{timezone.localdate()}.xlsx")
    except Exception:
        output.close()
        raise
