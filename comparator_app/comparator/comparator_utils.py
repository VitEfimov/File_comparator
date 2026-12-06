import re
import pandas as pd
import numpy as np

# def is_a_number(value):
#     return bool(re.fullmatch(r'-?\d+(\.\d+)?', str(value).strip()))


# def is_a_number(value):
#     if pd.isna(value):
#         return False
#     value = str(value).strip()
#     return bool(re.fullmatch(r'-?\d+(\.\d+)?', value))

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

# def is_a_number(value):
#     s = str(value).replace(',', '').strip()
#     try:
#         float(s)
#         return True
#     except:
#         return bool(re.fullmatch(r'-?\d+(\.\d+)?', s))
    
# def is_a_number(value):
#     s = str(value).replace(',', '').strip()
#     try:
#         float(s)
#         return True
#     except:
#         return False
    
# def is_a_number(value):
#     s = str(value).replace(',', '').strip()
#     try:
#         float(s)
#         return True
#     except:
#         return False

def build_key_value_dict(data):
    """Build dictionary that allows duplicate keys by storing lists of value arrays."""
    result = {}
    for row in data:
        key_tuple = tuple(row['key'])
        if key_tuple not in result:
            result[key_tuple] = []
        result[key_tuple].append(row['values'])
    return result


# def is_id_column(col_name: str) -> bool:
#     col_name = str(col_name).lower().replace(" ", "_")
#     return 'id' in col_name 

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
    except ValueError:
        return number
    
def check_headers(df1, df2, file_path1, file_path2, sheet_name, errors):
    if list(df1.columns) != list(df2.columns):
        df1_columns = set(df1.columns) - set(df2.columns)
        df2_columns = set(df2.columns) - set(df1.columns)
        missed_columns = df1.columns | df2.columns
        normalized_path1 = file_path1.replace('\\', '/')
        normalized_path2 = file_path2.replace('\\', '/')
        file1 = normalized_path1.split('/')[-2:]
        file2 = normalized_path2.split('/')[-2:]
        errors.append(f'FAIL: Headers do not match {sheet_name},'
                             f' file {file1}: {df1_columns}'
                             f' and file {file2}: {df2_columns}')
        return missed_columns
    return []
        
        
# def dictionary(df, errors):
#     try: 
#         list_of_dict = []
#         set_of_keys = set()
#         for _, row in df.iterrows():
#             row_dictionary = {'key': [], 'values': []}
#             for each in row:
#                 each = str(each).strip()
#                 if is_a_number(each):
#                     row_dictionary['values'].append(float(each) if '.' in each else int(each))
#                 else:
#                     if each not in set_of_keys:
#                         row_dictionary['key'].append(each)
#                         set_of_keys.add(each)
#                     else:
                        
#             list_of_dict.append(row_dictionary)
#         return list_of_dict
#     except ValueError as e:
#         errors.append(f'FAIL createing dictionary, {e}')
#         return []
    
    
def dictionary(df, errors):
    try:
        list_of_dict = []

        for _, row in df.iterrows():
            row_dictionary = {'key': [], 'values': []}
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

            existing = next((item for item in list_of_dict if item['key'] == row_dictionary['key']), None)
            if existing:
                existing['values'].extend(row_dictionary['values'])
            else:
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
        config = kwargs.get("config", {})
        if "custom_keys" in config and config["custom_keys"]:
            keys = [k.strip() for k in config["custom_keys"].split(",")]
            # Try to convert to int if digit
            config["custom_keys"] = [int(k) if k.isdigit() else k for k in keys]
        return func(*args, **kwargs)
    return wrapper

def custom_key_creator(data, custom_keys=None):
    result = []
    print('data',data)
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
        
    print('result', result)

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
        pd.to_datetime(value, errors='raise', infer_datetime_format=True)
        return True
    except Exception:
        return False
    
# def _is_date_like(value: str) -> bool:
#     if not isinstance(value, str):
#         return False
#     value = value.strip()
#     if not value:
#         return False
#     try:
#         pd.to_datetime(value, errors='raise', infer_datetime_format=True)
#         return True
#     except Exception:
#         return False
    