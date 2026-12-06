import re
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from comparator_app.reports.report_utils import (
    apply_border,
    bold_font,
    column_widths,
    green_fill,
    has_not_expected_or_missed,
    highlight_cells,
    is_positive_number,
    is_zero,
    red_fill,
)


def _safe_sheet_title(sheet_name: str) -> str:
    cleaned = re.sub(r'[\[\]:*?/\\]', '_', str(sheet_name or 'Report')).strip()
    return (cleaned or 'Report')[:31]


def highlighted_report(
    file_name,
    sheet_name,
    records,
    output_file,
    folder_1="",
    folder_2="",
    file_1="",
    file_2="",
):
    wb = Workbook()
    ws = wb.active
    ws.title = _safe_sheet_title(sheet_name)

    headers = [
        "Folder 1",
        "File 1",
        "Row File 1",
        "Folder 2",
        "File 2",
        "Row File 2",
        "Sheet",
        "Key",
        "Value File 1",
        "Value File 2",
        "Match",
        "Max_difference",
        "Difference",
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = bold_font

    pass_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    fail_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

    for record in records:
        rec_folder_1 = record.get('folder_1', folder_1)
        rec_file_1 = record.get('file_1', file_1 or file_name)
        row_file1 = record.get('row_file1', "")
        rec_folder_2 = record.get('folder_2', folder_2)
        rec_file_2 = record.get('file_2', file_2 or file_name)
        row_file2 = record.get('row_file2', "")
        rec_sheet = record.get('sheet_name', sheet_name)

        key_raw = record.get('key', "")
        if isinstance(key_raw, str) or "missing" in str(key_raw).lower():
            key = str(key_raw)
        else:
            key = " | ".join(str(k) for k in key_raw)

        value_file1 = str(record.get('value_file1', []))
        value_file2 = str(record.get('value_file2', []))
        match = record.get('match', "FAIL")
        difference = str(record.get('difference', {}))
        max_diff = record.get('max_diff', 0)

        row = [
            rec_folder_1,
            rec_file_1,
            row_file1,
            rec_folder_2,
            rec_file_2,
            row_file2,
            rec_sheet,
            key,
            value_file1,
            value_file2,
            match,
            max_diff,
            difference,
        ]
        ws.append(row)

        fill = pass_fill if match == "PASS" else fail_fill
        current_row = ws.max_row
        for col in range(1, len(headers) + 1):
            ws.cell(row=current_row, column=col).fill = fill

    apply_border(ws)

    for col in ws.columns:
        max_length = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_length + 2, 60)

    wb.save(output_file)


def total_report(records, output_file, execution_time=None, comparison_mode=None):
    generate_excel_report(
        records=records,
        output_file=output_file,
        bold_header=True,
        highlight_rules=[
            {
                "coords": (1, 1),
                "condition": has_not_expected_or_missed,
                "fill_pass": red_fill
            },
            {
                "coords": (3, 3),
                "condition": has_not_expected_or_missed,
                "fill_pass": red_fill
            },
            {
                "coords": (6, 6),
                "condition": is_positive_number,
                "fill_pass": green_fill,
                "fill_fail": red_fill
            },
            {
                "coords": (7, 10),
                "condition": is_zero,
                "fill_pass": green_fill,
                "fill_fail": red_fill
            }
        ],
        execution_time=execution_time,
        comparison_mode=comparison_mode,
    )


def generate_excel_report(
    records,
    output_file: str,
    highlight_rules: list = None,
    bold_header: bool = False,
    execution_time=None,
    comparison_mode=None,
):
    try:
        df = pd.DataFrame(records)
        df.to_excel(output_file, index=False)

        wb = load_workbook(output_file)
        ws = wb.active

        column_widths(ws)
        apply_border(ws)
        col_name_to_idx = {cell.value: idx + 1 for idx, cell in enumerate(ws[1])}

        if highlight_rules:
            for rule in highlight_rules:
                column = rule.get("column")
                coords = rule.get("coords")
                condition = rule["condition"]
                fill_pass = rule.get("fill_pass")
                fill_fail = rule.get("fill_fail")

                if column:
                    if column not in col_name_to_idx:
                        continue
                    col_idx = col_name_to_idx[column]
                    highlight_cells(ws, (col_idx, col_idx), condition, fill_pass, fill_fail)
                elif coords:
                    highlight_cells(ws, coords, condition, fill_pass, fill_fail)

        if bold_header:
            for cell in ws[1]:
                cell.font = bold_font

        if execution_time is not None:
            mode_label = f" ({comparison_mode})" if comparison_mode else ""
            ws.append([])
            ws.append([f"Total Execution Time{mode_label}", f"{float(execution_time):.4f} seconds"])
            for cell in ws[ws.max_row]:
                cell.font = bold_font
            column_widths(ws)

        wb.save(output_file)
        print(f'REPORT saved at: {output_file}', 'OKGREEN')

    except Exception as e:
        print(f'ERROR creating REPORT: {e}', "FAIL")
