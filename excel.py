from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


def create_excel(global_count: dict, line_counts: dict) -> BytesIO:

    wb = Workbook(write_only=True)
    ws = wb.create_sheet(title="Report")

    ws.append(["word", "total_count", "line_counts"])

    for word in sorted(global_count):
        counts_str = ",".join(map(str, line_counts[word]))
        ws.append([word, global_count[word], counts_str])

    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream