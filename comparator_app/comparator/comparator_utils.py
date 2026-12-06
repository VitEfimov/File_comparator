import os
import re
import pandas as pd
import numpy as np


def is_a_number(value):
    """Robust check for numeric or numeric-like values (handles Excel artifacts)."""
    if value is None or pd.isna(value):
        return False

    # Already numeric
    if isinstance(value, (int, float, np.integer, np.floating)):
        return True

    s = str(value).replace(',', '').replace('\r', '').replace('\n', '').strip()

    # Remove potential invisible characters (like non-breaking spaces)
    s = ''.join(ch for ch in s if ch.isprintable())

    if s == '':
        return False

    # Regex match (int or float)
    if re.fullmatch(r'-?\d+(\.\d+)?', s):
        return True

    # Try conversion as fallback
    try:
        float(s)
        return True
    except Exception:
        return False


def parse_number(value):
    """Parse a numeric or numeric-like value into float, returning None if empty or non-numeric."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    s = str(value).replace(',', '').replace('\r', '').replace('\n', '').strip()
    s = ''.join(ch for ch in s if ch.isprintable())
    if s == '':
        return None
    try:
        return float(s)
    except Exception:
        return None


def extract_folder_and_file(file_path):
    """Extract (folder_name, file_name) from a file path."""
    if not file_path:
        return ('', '')
    norm_path = os.path.normpath(file_path)
    file_name = os.path.basename(norm_path)
    folder_name = os.path.basename(os.path.dirname(norm_path))
    return (folder_name, file_name)


def parse_custom_keys(custom_keys):
    """Normalize custom_keys from comma-separated string or iterable to a list of column names/indices."""
    if not custom_keys:
        return None
    if isinstance(custom_keys, str):
        keys = [k.strip() for k in custom_keys.split(',') if k.strip()]
        return [int(k) if k.isdigit() else k for k in keys]
    if isinstance(custom_keys, (list, tuple)):
        result = []
        for k in custom_keys:
            if isinstance(k, int):
                result.append(k)
            elif isinstance(k, str) and k.strip():
                s = k.strip()
                result.append(int(s) if s.isdigit() else s)
        return result or None
    return None


def classify_columns(df1, df2=None, custom_keys=None):
    """
    Classify common columns into (key_cols, numeric_cols) preserving original column order.
    Empty/whitespace cells are excluded when computing the numeric ratio so sparse numeric
    columns are not misclassified as key columns.
    """
    if df2 is not None:
        common_cols = [col for col in df1.columns if col in df2.columns]
    else:
        common_cols = list(df1.columns)

    parsed_custom = parse_custom_keys(custom_keys)
    if parsed_custom:
        key_cols = []
        for k in parsed_custom:
            if isinstance(k, int):
                if 0 <= k < len(df1.columns):
                    col = df1.columns[k]
                    if col in common_cols and col not in key_cols:
                        key_cols.append(col)
            elif k in common_cols and k not in key_cols:
                key_cols.append(k)
        numeric_cols = [col for col in common_cols if col not in key_cols]
        return key_cols, numeric_cols

    key_cols = []
    numeric_cols = []

    for col in common_cols:
        if is_id_column(col):
            key_cols.append(col)
            continue

        series = df1[col].dropna()
        non_empty = series[series.astype(str).str.strip() != '']

        if len(non_empty) == 0 and df2 is not None and col in df2.columns:
            series2 = df2[col].dropna()
            non_empty = series2[series2.astype(str).str.strip() != '']

        if len(non_empty) > 0:
            numeric_count = non_empty.apply(is_a_number).sum()
            if numeric_count / len(non_empty) > 0.9:
                numeric_cols.append(col)
                continue

        key_cols.append(col)

    return key_cols, numeric_cols


def build_key_value_dict(data):
    """Build dictionary that allows duplicate keys by storing lists of value arrays."""
    result = {}
    for row in data:
        key_tuple = tuple(row['key'])
        if key_tuple not in result:
            result[key_tuple] = []
        result[key_tuple].append(row['values'])
    return result


def is_id_column(col_name: str) -> bool:
    col_name = str(col_name).lower().strip()
    # Accept common patterns related to "id" or identifiers
    id_patterns = [
        r'\bid\b',               # exact 'id'
        r'\b\w+_id\b',           # user_id, account_id
        r'\bid_\w+\b',           # id_code, id_number
        r'\bidentifier\b',       # identifier
        r'\bidentity\b',         # identity
        r'\bidnum\b',            # idnum
        r'\bidnumber\b',         # idnumber
        r'\bid_code\b',          # id_code
    ]
    # Reject false positives like 'idle'
    if 'idle' in col_name:
        return False

    return any(re.search(p, col_name) for p in id_patterns)


def round_number(number, decimal):
    try:
        return round(float(number), decimal)
    except (ValueError, TypeError):
        return number


def check_headers(df1, df2, file_path1, file_path2, sheet_name, errors):
    if list(df1.columns) != list(df2.columns):
        df1_columns = set(df1.columns) - set(df2.columns)
        df2_columns = set(df2.columns) - set(df1.columns)
        missed_columns = sorted(df1_columns | df2_columns)
        normalized_path1 = file_path1.replace('\\', '/')
        normalized_path2 = file_path2.replace('\\', '/')
        file1 = normalized_path1.split('/')[-2:]
        file2 = normalized_path2.split('/')[-2:]
        errors.append(
            f'FAIL: Headers do not match {sheet_name},'
            f' file {file1}: {df1_columns}'
            f' and file {file2}: {df2_columns}'
        )
        return missed_columns
    return []


def dictionary(df, errors):
    try:
        list_of_dict = []

        for idx, (_, row) in enumerate(df.iterrows()):
            row_dictionary = {'key': [], 'values': [], 'row_num': idx + 2}
            seen_keys = set()

            for each in row:
                if pd.isna(each) or str(each).strip() == '':
                    continue

                each_str = str(each).strip()
                if is_a_number(each_str):
                    row_dictionary['values'].append(float(each_str) if '.' in each_str else int(each_str))
                else:
                    if each_str not in seen_keys:
                        row_dictionary['key'].append(each_str)
                        seen_keys.add(each_str)

            list_of_dict.append(row_dictionary)

        return list_of_dict

    except Exception as e:
        errors.append(f'FAIL creating dictionary: {e}')
        return []


def key_creator(data, prefix='key'):
    for i, item in enumerate(data, start=1):
        item['key'] = [f'{prefix}{i}']
    return data


def apply_custom_keys(func):
    def wrapper(*args, **kwargs):
        config = kwargs.get("config")
        if config is None and len(args) >= 3 and isinstance(args[2], dict):
            config = args[2]
        if config and config.get("custom_keys"):
            config["custom_keys"] = parse_custom_keys(config["custom_keys"])
        return func(*args, **kwargs)
    return wrapper


def custom_key_creator(data, custom_keys=None):
    result = []
    for row in data:
        if isinstance(row, dict):
            keys = []
            values = []

            if custom_keys:
                for key in custom_keys:
                    if isinstance(key, int):
                        keys.append(str(list(row.values())[key]))
                    elif key in row:
                        keys.append(str(row[key]))
            else:
                for k, v in row.items():
                    if isinstance(v, str):
                        keys.append(str(v))
                    else:
                        values.append(v)

            values = [v for k, v in row.items() if isinstance(v, (int, float))]

        else:
            keys = [str(row[i]) for i in custom_keys] if custom_keys else [str(x) for x in row if isinstance(x, str)]
            values = [x for x in row if isinstance(x, (int, float))]

        result.append({'key': tuple(keys), 'values': values})

    return result


def _is_date_like(value: str) -> bool:
    if not isinstance(value, str):
        return False

    value = value.strip()
    if not value:
        return False

    if re.fullmatch(r'\d+', value):
        return False

    if not any(sep in value for sep in ['-', '/', ':', '.', ' ']):
        return False

    try:
        pd.to_datetime(value, errors='raise')
        return True
    except Exception:
        return False

    