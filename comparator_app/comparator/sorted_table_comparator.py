import os
import pandas as pd
from comparator_app.comparator.comparator_utils import (
    check_headers,
    classify_columns,
    extract_folder_and_file,
    parse_number,
    round_number,
)


def _norm_key_val(val):
    if val is None or pd.isna(val):
        return ''
    return str(val).strip()


def compare_table_by_merged(
    file_name,
    file_path1,
    file_path2,
    sheet_name,
    df1,
    df2,
    config,
    key_columns=None,
):
    errors = config.get('errors', [])
    decimal = config.get('decimal', 5)
    print_difference = config.get('print_difference', False)
    custom_keys = key_columns if key_columns is not None else config.get('custom_keys')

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

    # Header check
    total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

    if len(df1) != len(df2):
        errors.append(f'ERROR: {file_name} ({sheet_name}) - number of rows mismatch ({len(df1)} vs {len(df2)})')

    key_cols, numeric_cols = classify_columns(df1, df2, custom_keys=custom_keys)

    # Preserve original natural order (Excel/CSV row numbers start at 2 because row 1 is header).
    # Do NOT sort either DataFrame.
    df1_work = df1.reset_index(drop=True).copy()
    df2_work = df2.reset_index(drop=True).copy()
    df1_work['__row_num__'] = range(2, len(df1_work) + 2)
    df2_work['__row_num__'] = range(2, len(df2_work) + 2)

    use_row_order_key = False
    if not key_cols:
        use_row_order_key = True
        errors.append(f'INFO: {file_name}, {sheet_name} - no key columns found, comparing by natural row order')
        merge_keys = ['__row_num__']
    else:
        merge_keys = []
        for idx_k, k in enumerate(key_cols):
            norm_col = f'__key_{idx_k}__'
            df1_work[norm_col] = df1_work[k].map(_norm_key_val)
            df2_work[norm_col] = df2_work[k].map(_norm_key_val)
            merge_keys.append(norm_col)

        # Disambiguate duplicate keys in natural order without sorting (avoids Cartesian blow-up)
        df1_work['__dup_idx__'] = df1_work.groupby(merge_keys, sort=False).cumcount()
        df2_work['__dup_idx__'] = df2_work.groupby(merge_keys, sort=False).cumcount()
        merge_keys.append('__dup_idx__')

    merged = df1_work.merge(
        df2_work,
        on=merge_keys,
        how='outer',
        suffixes=('__f1', '__f2'),
        indicator=True,
        sort=False,
    )

    # pandas outer merge reorders keys internally even with sort=False;
    # restore original natural row order (file 1 rows 2..N in order, then file 2-only rows in order).
    if not use_row_order_key:
        left_present = merged[merged['__row_num____f1'].notna()].sort_values('__row_num____f1', kind='mergesort')
        right_only = merged[merged['__row_num____f1'].isna()].sort_values('__row_num____f2', kind='mergesort')
        merged = pd.concat([left_present, right_only], ignore_index=True)
    else:
        merged = merged.sort_values('__row_num__', kind='mergesort').reset_index(drop=True)

    differences = []
    highlighted = []

    for _, row in merged.iterrows():
        merge_flag = row['_merge']

        if use_row_order_key:
            row_num_1 = int(row['__row_num__']) if merge_flag in ('both', 'left_only') else 'Missing'
            row_num_2 = int(row['__row_num__']) if merge_flag in ('both', 'right_only') else 'Missing'
            key_vals = (f"Row {int(row['__row_num__'])}",)
        else:
            row_num_1 = int(row['__row_num____f1']) if pd.notna(row.get('__row_num____f1')) else 'Missing'
            row_num_2 = int(row['__row_num____f2']) if pd.notna(row.get('__row_num____f2')) else 'Missing'
            key_vals = tuple(row[f'__key_{idx_k}__'] for idx_k in range(len(key_cols)))

        if merge_flag == 'both':
            row1_display = []
            row2_display = []
            row_diffs = {}
            row_max_diff = 0.0
            row_failed = False

            for col in numeric_cols:
                val1 = row.get(f'{col}__f1')
                val2 = row.get(f'{col}__f2')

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
                    s1 = _norm_key_val(val1)
                    s2 = _norm_key_val(val2)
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
        else:
            is_left = merge_flag == 'left_only'
            existing_suffix = '__f1' if is_left else '__f2'
            existing_vals = []
            for col in numeric_cols:
                raw_v = row.get(f'{col}{existing_suffix}')
                num_v = parse_number(raw_v)
                existing_vals.append(round_number(num_v, decimal) if num_v is not None else _norm_key_val(raw_v))

            missing_label = label2 if is_left else label1
            missing_note = f'ROW_MISSING_IN_{missing_label}'

            record = {
                'folder_1': folder1,
                'file_1': file1_name,
                'row_file1': row_num_1,
                'folder_2': folder2,
                'file_2': file2_name,
                'row_file2': row_num_2,
                'sheet_name': sheet_name,
                'key': key_vals,
                'value_file1': existing_vals if is_left else 'Missing',
                'value_file2': 'Missing' if is_left else existing_vals,
                'match': 'FAIL',
                'max_diff': 0,
                'difference': missing_note,
            }
            differences.append(record)
            highlighted.append(record)
            total['key_fail'] += 1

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
