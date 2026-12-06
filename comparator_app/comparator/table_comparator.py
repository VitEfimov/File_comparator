from comparator_app.comparator.comparator_utils import dictionary, key_creator, check_headers, round_number, custom_key_creator

def compare_table(file_name,
                  file_path1,
                  file_path2,
                  sheet_name,
                  df1, df2, config):
    
    errors = config.get('errors', [])
    decimal = config.get('decimal', 5)
    print_difference = config.get('print_difference', False)
    custom_keys = config.get('custom_keys')


    total = {
        'number_fail': 0,
        'key_fail': 0,
        'pass': 0,
        'total_rows': 0,
        'sum_value_differences': 0,
        'max_difference': 0,
        'max': 0,
        'missed_headers': 0,
        'summary_differences': []
    }

    total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

    data1 = dictionary(df1,errors)
    data2 = dictionary(df2,errors)
    

    if len(data1) != len(data2):
        msg = f'ERROR: {file_name} - number of rows mismatch'
        errors.append(msg)

    differences = []
    highlighted = []
    missed_keys = []
    
    # print('custom_keys',custom_keys)
    # print('df1',df1)
    if custom_keys:
        dict1 = {tuple(row['key']): row['values'] for row in custom_key_creator(data1, custom_keys=config.get("custom_keys"))}
        dict2 = {tuple(row['key']): row['values'] for row in custom_key_creator(data2, custom_keys=config.get("custom_keys"))}
    else:
        
        dict1 = {tuple(row['key']): row['values'] for row in data1}
        dict2 = {tuple(row['key']): row['values'] for row in data2}
    # print(dict1)
    
    if len(dict1) != len(data1) or len(dict2) != len(data2):
        is_str = False
        for x in data1[1]:
            if isinstance(x, str):
                is_str = True
                
        if not is_str:
            data1 = key_creator(data1)
            data2 = key_creator(data2)
            dict1 = {tuple(row['key']): row['values'] for row in data1}
            dict2 = {tuple(row['key']): row['values'] for row in data2}
            errors.append(f'FAIL {file_name}, {sheet_name} - custom keys added')
    
    keys1 = set(dict1.keys())
    keys2 = set(dict2.keys())
    all_keys = keys1 | keys2

    for key in all_keys:
        if key not in dict1:
            total['total_rows'] += 1
            total['key_fail'] += 1
            missed_keys.append(f'{key} missing in {file_name}, {sheet_name}')
            continue
        if key not in dict2:
            total['total_rows'] += 1
            total['key_fail'] += 1
            missed_keys.append(f'{key} missing in {file_name}, {sheet_name}')
            continue

        row1_val = [round_number(val, decimal) for val in dict1[key]]
        row2_val = [round_number(val, decimal) for val in dict2[key]]

        total['total_rows'] += 1
        difference = {}

        if row1_val == row2_val:
            match_status_val = 'PASS'
            total['pass'] += 1
        else:
            match_status_val = 'FAIL'
            # total['number_fail'] += 1

            if len(row1_val) == len(row2_val):
                row_diffs = [abs(v2 - v1) for v1, v2 in zip(row1_val, row2_val)]
                max_diff = max(row_diffs)
                total['max_difference'] = max(total['max_difference'], max_diff)

                significant_diffs = [v2 - v1 for v1, v2 in zip(row1_val, row2_val) if abs(v2 - v1) > 10 ** -decimal]
                difference = {i+1: round_number(abs(v2 - v1), decimal) for i, (v1, v2) in enumerate(zip(row1_val, row2_val)) if abs(v2 - v1) > 10 ** -decimal}

                total['sum_value_differences'] += round_number(sum(difference.values()), decimal)

                if total['max'] < max_diff:
                    total['max'] = round_number(max_diff, decimal)
            else:
                # diff1 = [val for val in row1_val if val not in row2_val]
                # diff2 = [val for val in row2_val if val not in row1_val]
                # difference = [abs(round_number(d, decimal)) for d in (diff1 + diff2) if abs(d) > 10 ** -decimal]
                difference = {
                    i: round_number(v2 - v1, decimal)
                    for i, (v1, v2) in enumerate(zip(row1_val, row2_val))
                    if i < len(row1_val) and i < len(row2_val) and abs(v2 - v1) > 10 ** -decimal
                }
                total['sum_value_differences'] += round_number(sum(difference.values()), decimal)
                
            total['number_fail'] += len(difference)

            differences.append({
                'key': key,
                'value_file1': row1_val,
                'value_file2': row2_val,
                'max_diff': round_number(max(difference) if difference else 0, decimal),
                'difference': difference
            })

        highlighted.append({
            'key': key,
            'value_file1': row1_val,
            'value_file2': row2_val,
            'match': match_status_val,
            'difference': difference,
            'max_diff': round_number(max(difference.values()) if difference.values() else 0, decimal)

        })

    for x in missed_keys:
        differences.append({'key': x})
        highlighted.append({'key': x})
        
    if print_difference:
        print(f'----- file name: {file_name}, sheet name: {sheet_name} -----\n')
        for x in highlighted:
            try:
                if x.get('difference'):  
                    print("KEY:", x['key'])
                    print("File 1 Values:", x['value_file1'])
                    print("File 2 Values:", x['value_file2'])
                    print("Differences:", x['difference'])
                    print("Max Diff:", x['max_diff'])
                    print("------")

            except KeyError as e:
                print(f"⚠️ Missing key: {e}")
                print(f"Full record: {x}")
        if missed_keys:
            for x in missed_keys:
                print(f'Missed keys: {x}')
    total['summary_differences'] = differences
    total['total_rows'] = df1.shape[0]  
    # total['total_rows'] = df1.size()
    
    return total, highlighted







# from comparator_app.comparator.comparator_utils import dictionary, key_creator, check_headers, round_number, custom_key_creator, build_key_value_dict
# import re

# def is_a_number(value):
#     """Check if a value is numeric (including floats and ints)."""
#     try:
#         float(str(value).replace(',', '').strip())
#         return True
#     except:
#         return False


# def compare_table(file_name, file_path1, file_path2, sheet_name, df1, df2, config):

#     errors = config.get('errors', [])
#     decimal = config.get('decimal', 5)
#     print_difference = config.get('print_difference', False)
#     custom_keys = config.get('custom_keys')

#     total = {
#         'number_fail': 0,
#         'key_fail': 0,
#         'pass': 0,
#         'total_rows': 0,
#         'sum_value_differences': 0,
#         'max_difference': 0,
#         'max': 0,
#         'missed_headers': 0,
#         'summary_differences': []
#     }

#     total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

#     # build data dicts
#     data1 = dictionary(df1, errors)
#     data2 = dictionary(df2, errors)

#     if len(data1) != len(data2):
#         errors.append(f'ERROR: {file_name} - number of rows mismatch')

#     differences = []
#     highlighted = []
#     missed_keys = []


#     if custom_keys:
#         data1 = custom_key_creator(data1, custom_keys=config.get("custom_keys"))
#         data2 = custom_key_creator(data2, custom_keys=config.get("custom_keys"))
#     else:
#         data1 = key_creator(data1)
#         data2 = key_creator(data2)

#     # ✅ Detect id columns and include them into keys
#     id_columns = [col for col in df1.columns if re.search(r'id', col, re.IGNORECASE)]
#     if id_columns:
#         data1 = custom_key_creator(data1, custom_keys=id_columns)
#         data2 = custom_key_creator(data2, custom_keys=id_columns)

#     # ✅ build dicts that preserve duplicates
#     dict1 = build_key_value_dict(data1)
#     dict2 = build_key_value_dict(data2)

#     # ✅ Re-check uniqueness fallback
#     if len(dict1) != len(data1) or len(dict2) != len(data2):
#         data1 = key_creator(data1)
#         data2 = key_creator(data2)
#         dict1 = build_key_value_dict(data1)
#         dict2 = build_key_value_dict(data2)
#         errors.append(f'FAIL {file_name}, {sheet_name} - custom keys added')


#     # if custom_keys:
#     #     dict1 = {tuple(row['key']): row['values'] for row in custom_key_creator(data1, custom_keys=config.get("custom_keys"))}
#     #     dict2 = {tuple(row['key']): row['values'] for row in custom_key_creator(data2, custom_keys=config.get("custom_keys"))}
#     # else:
#     #     dict1 = {tuple(row['key']): row['values'] for row in data1}
#     #     dict2 = {tuple(row['key']): row['values'] for row in data2}

#     # # ✅ If column names contain any variation of "id", ensure they’re part of the key
#     # id_columns = [col for col in df1.columns if re.search(r'id', col, re.IGNORECASE)]
#     # if id_columns:
#     #     data1 = custom_key_creator(data1, custom_keys=id_columns)
#     #     data2 = custom_key_creator(data2, custom_keys=id_columns)
#     #     dict1 = {tuple(row['key']): row['values'] for row in data1}
#     #     dict2 = {tuple(row['key']): row['values'] for row in data2}

#     # # ensure keys are unique
#     # if len(dict1) != len(data1) or len(dict2) != len(data2):
#     #     data1 = key_creator(data1)
#     #     data2 = key_creator(data2)
#     #     dict1 = {tuple(row['key']): row['values'] for row in data1}
#     #     dict2 = {tuple(row['key']): row['values'] for row in data2}
#     #     errors.append(f'FAIL {file_name}, {sheet_name} - custom keys added')

#     keys1 = set(dict1.keys())
#     keys2 = set(dict2.keys())
#     all_keys = keys1 | keys2

#     for key in all_keys:
#         if key not in dict1:
#             total['total_rows'] += 1
#             total['key_fail'] += 1
#             missed_keys.append(f'{key} missing in {file_name}, {sheet_name}')
#             continue
#         if key not in dict2:
#             total['total_rows'] += 1
#             total['key_fail'] += 1
#             missed_keys.append(f'{key} missing in {file_name}, {sheet_name}')
#             continue

#         row1_val = dict1[key]
#         row2_val = dict2[key]

#         # ✅ safely convert numeric values only
#         numeric_pairs = []
#         for v1, v2 in zip(row1_val, row2_val):
#             if is_a_number(v1) and is_a_number(v2):
#                 numeric_pairs.append((round_number(float(v1), decimal), round_number(float(v2), decimal)))
#             else:
#                 numeric_pairs.append((v1, v2))

#         total['total_rows'] += 1
#         difference = {}

#         # compare values
#         if all(v1 == v2 for v1, v2 in numeric_pairs):
#             match_status_val = 'PASS'
#             total['pass'] += 1
#         else:
#             match_status_val = 'FAIL'

#             for i, (v1, v2) in enumerate(numeric_pairs):
#                 if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
#                     diff = round_number(abs(v2 - v1), decimal)
#                     if diff > 10 ** -decimal:
#                         difference[i + 1] = diff

#             if difference:
#                 total['number_fail'] += len(difference)
#                 total['sum_value_differences'] += round_number(sum(difference.values()), decimal)
#                 total['max_difference'] = max(total['max_difference'], max(difference.values()))
#                 total['max'] = max(total['max'], max(difference.values()))

#             differences.append({
#                 'key': key,
#                 'value_file1': row1_val,
#                 'value_file2': row2_val,
#                 'difference': difference,
#                 'max_diff': round_number(max(difference.values()) if difference else 0, decimal)
#             })

#         highlighted.append({
#             'key': key,
#             'value_file1': row1_val,
#             'value_file2': row2_val,
#             'match': match_status_val,
#             'difference': difference,
#             'max_diff': round_number(max(difference.values()) if difference else 0, decimal)
#         })

#     # include missing keys
#     for x in missed_keys:
#         differences.append({'key': x})
#         highlighted.append({'key': x})

#     # print if needed
#     if print_difference:
#         print(f'----- file name: {file_name}, sheet name: {sheet_name} -----\n')
#         for x in highlighted:
#             if x.get('difference'):
#                 print("KEY:", x['key'])
#                 print("File 1 Values:", x['value_file1'])
#                 print("File 2 Values:", x['value_file2'])
#                 print("Differences:", x['difference'])
#                 print("Max Diff:", x['max_diff'])
#                 print("------")

#         if missed_keys:
#             for x in missed_keys:
#                 print(f'Missed keys: {x}')

#     total['summary_differences'] = differences
#     return total, highlighted
