import os
import pandas as pd
from comparator_app.comparator.comparator_utils import apply_custom_keys, round_number
from comparator_app.comparator.sheet_comparator import compare_sheets


@apply_custom_keys
def simple_compare(file1_path, file2_path, config):
    decimal = config.get('decimal', 5)
    total_sheets, all_highlighted = compare_sheets(file1_path, file2_path, config)

    rows = []
    for each in total_sheets:
        rows.append({
            'file_name': each['file_name'] or (os.path.basename(file1_path) + ' | ' + os.path.basename(file2_path)),
            'file_executions': 1 if each['executed_sheets'] > 0 else 0,
            'sheet_name': each['sheet_name'],
            'executed_sheets': each['executed_sheets'],
            'total_rows': each['total_rows'],
            'pass': each['pass'],
            'number_fail': each['number_fail'],
            'key_fail': each['key_fail'],
            'sum_value_differences': round_number(each['sum_value_differences'], decimal),
            'max_difference': round_number(each['max_difference'], decimal),
        })

    df_total = pd.DataFrame(rows)
    return df_total, all_highlighted
