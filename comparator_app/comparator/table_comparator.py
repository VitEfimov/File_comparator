import pandas as pd
from comparator_app.comparator.comparator_utils import (
    check_headers,
    classify_columns,
    extract_folder_and_file,
    parse_number,
    round_number,
)


def _norm_val(val):
    if val is None or pd.isna(val):
        return ''
    return str(val).strip()


def _build_ordered_row_map(df, key_cols, numeric_cols, use_row_order_key=False):
    """
    Build an insertion-ordered dict preserving the DataFrame's natural row order (no sorting).
    Each entry tracks its natural Excel/CSV row number (row 1 = header, first data row = 2)
    and disambiguates duplicate keys by occurrence count.
    """
    row_map = {}
    key_counts = {}

    for pos_idx, (_, row) in enumerate(df.iterrows()):
        natural_row_num = pos_idx + 2
        if use_row_order_key:
            key_tuple = (f'Row {natural_row_num}',)
            unique_key = (natural_row_num,)
        else:
            key_tuple = tuple(_norm_val(row[k]) for k in key_cols)
            dup_idx = key_counts.get(key_tuple, 0)
            key_counts[key_tuple] = dup_idx + 1
            unique_key = (key_tuple, dup_idx)

        raw_values = [row[col] for col in numeric_cols]
        row_map[unique_key] = {
            'row_num': natural_row_num,
            'key': key_tuple,
            'raw_values': raw_values,
        }

    return row_map


def compare_table(
    file_name,
    file_path1,
    file_path2,
    sheet_name,
    df1,
    df2,
    config,
):
    errors = config.get('errors', [])
    decimal = config.get('decimal', 5)
    print_difference = config.get('print_difference', False)
    custom_keys = config.get('custom_keys')

    folder1, file1_name = extract_folder_and_file(file_path1)
    folder2, file2_name = extract_folder_and_file(file_path2)
    label1 = f"{folder1}/{file1_name}" if folder1 else file1_name
    label2 = f"{folder2}/{file2_name}" if folder2 else file2_name

    total = {
        'number_fail': 0,
        'key_fail': 0,
        'pass': 0,
        'total_rows': max(len(df1), len(df2)),
        'sum_value_differences': 0.0,
        'max_difference': 0.0,
        'max': 0.0,
        'missed_headers': [],
        'summary_differences': [],
    }

    total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

    if len(df1) != len(df2):
        errors.append(f'ERROR: {file_name} ({sheet_name}) - number of rows mismatch ({len(df1)} vs {len(df2)})')

    key_cols, numeric_cols = classify_columns(df1, df2, custom_keys=custom_keys)

    use_row_order_key = False
    if not key_cols:
        use_row_order_key = True
        errors.append(f'INFO: {file_name}, {sheet_name} - no key columns found, comparing by natural row order')

    # Preserve original natural order without sorting
    dict1 = _build_ordered_row_map(df1, key_cols, numeric_cols, use_row_order_key=use_row_order_key)
    dict2 = _build_ordered_row_map(df2, key_cols, numeric_cols, use_row_order_key=use_row_order_key)

    # Iterate in natural order: all rows from file 1 in original order, then file 2-only rows in original order
    ordered_keys = list(dict1.keys()) + [k for k in dict2.keys() if k not in dict1]

    differences = []
    highlighted = []

    for unique_key in ordered_keys:
        in_1 = unique_key in dict1
        in_2 = unique_key in dict2

        if not in_1 or not in_2:
            total['key_fail'] += 1
            if in_1:
                entry = dict1[unique_key]
                row_num_1 = entry['row_num']
                row_num_2 = 'Missing'
                existing_vals = [
                    round_number(parse_number(v), decimal) if parse_number(v) is not None else _norm_val(v)
                    for v in entry['raw_values']
                ]
                missing_note = f'ROW_MISSING_IN_{label2}'
                record = {
                    'folder_1': folder1,
                    'file_1': file1_name,
                    'row_file1': row_num_1,
                    'folder_2': folder2,
                    'file_2': file2_name,
                    'row_file2': row_num_2,
                    'sheet_name': sheet_name,
                    'key': entry['key'],
                    'value_file1': existing_vals,
                    'value_file2': 'Missing',
                    'match': 'FAIL',
                    'max_diff': 0,
                    'difference': missing_note,
                }
            else:
                entry = dict2[unique_key]
                row_num_1 = 'Missing'
                row_num_2 = entry['row_num']
                existing_vals = [
                    round_number(parse_number(v), decimal) if parse_number(v) is not None else _norm_val(v)
                    for v in entry['raw_values']
                ]
                missing_note = f'ROW_MISSING_IN_{label1}'
                record = {
                    'folder_1': folder1,
                    'file_1': file1_name,
                    'row_file1': row_num_1,
                    'folder_2': folder2,
                    'file_2': file2_name,
                    'row_file2': row_num_2,
                    'sheet_name': sheet_name,
                    'key': entry['key'],
                    'value_file1': 'Missing',
                    'value_file2': existing_vals,
                    'match': 'FAIL',
                    'max_diff': 0,
                    'difference': missing_note,
                }

            differences.append(record)
            highlighted.append(record)
            continue

        entry1 = dict1[unique_key]
        entry2 = dict2[unique_key]
        row_num_1 = entry1['row_num']
        row_num_2 = entry2['row_num']
        key_vals = entry1['key']

        row1_display = []
        row2_display = []
        row_diffs = {}
        row_max_diff = 0.0
        row_failed = False

        for col, val1, val2 in zip(numeric_cols, entry1['raw_values'], entry2['raw_values']):
            n1 = parse_number(val1)
            n2 = parse_number(val2)

            if n1 is not None and n2 is not None:
                r1 = round_number(n1, decimal)
                r2 = round_number(n2, decimal)
                row1_display.append(r1)
                row2_display.append(r2)

                if r1 != r2:
                    row_failed = True
                    signed_diff = round_number(r2 - r1, decimal)
                    abs_diff = round_number(abs(r2 - r1), decimal)
                    row_diffs[col] = signed_diff
                    row_max_diff = max(row_max_diff, abs_diff)
                    total['number_fail'] += 1
                    total['sum_value_differences'] += abs_diff
                    total['max_difference'] = max(total['max_difference'], abs_diff)
            else:
                s1 = _norm_val(val1)
                s2 = _norm_val(val2)
                row1_display.append(s1 if n1 is None else round_number(n1, decimal))
                row2_display.append(s2 if n2 is None else round_number(n2, decimal))

                if s1 != s2:
                    row_failed = True
                    row_diffs[col] = f"'{s1}' vs '{s2}'"
                    total['number_fail'] += 1

        row_max_diff = round_number(row_max_diff, decimal)

        if not row_failed:
            match_status = 'PASS'
            total['pass'] += 1
        else:
            match_status = 'FAIL'
            differences.append({
                'folder_1': folder1,
                'file_1': file1_name,
                'row_file1': row_num_1,
                'folder_2': folder2,
                'file_2': file2_name,
                'row_file2': row_num_2,
                'sheet_name': sheet_name,
                'key': key_vals,
                'value_file1': row1_display,
                'value_file2': row2_display,
                'max_diff': row_max_diff,
                'difference': row_diffs,
            })

        highlighted.append({
            'folder_1': folder1,
            'file_1': file1_name,
            'row_file1': row_num_1,
            'folder_2': folder2,
            'file_2': file2_name,
            'row_file2': row_num_2,
            'sheet_name': sheet_name,
            'key': key_vals,
            'value_file1': row1_display,
            'value_file2': row2_display,
            'match': match_status,
            'max_diff': row_max_diff,
            'difference': row_diffs,
        })

    total['sum_value_differences'] = round_number(total['sum_value_differences'], decimal)
    total['max_difference'] = round_number(total['max_difference'], decimal)
    total['max'] = total['max_difference']
    total['summary_differences'] = differences

    if print_difference and differences:
        print(f'----- Folder 1: {folder1} ({file1_name}) vs Folder 2: {folder2} ({file2_name}) | Sheet: {sheet_name} -----\n')
        for diff_item in differences:
            r1 = diff_item['row_file1']
            r2 = diff_item['row_file2']
            print(f"Row ({label1}): {r1} | Row ({label2}): {r2}")
            print(f"KEY: {diff_item['key']}")
            if isinstance(diff_item['difference'], str) and diff_item['difference'].startswith('ROW_MISSING_IN_'):
                print(f"Status: {diff_item['difference']}")
            else:
                print(f"File 1 Values: {diff_item['value_file1']}")
                print(f"File 2 Values: {diff_item['value_file2']}")
                print(f"Differences: {diff_item['difference']}")
                print(f"Max Diff: {diff_item['max_diff']}")
            print("------")

    return total, highlighted
