import pandas as pd
import os
from comparator_app.comparator.comparator_utils import check_headers, round_number, is_a_number, is_id_column, _is_date_like
def compare_table_by_merged(
    file_name,
    file_path1,
    file_path2,
    sheet_name,
    df1,
    df2,
    config,
    key_columns=None
):
    errors = config.get('errors', [])
    decimal = config.get('decimal', 5)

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

    # Header check
    total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

    key_cols = []
    numeric_cols = []
    
    # print(df1)
    

    # for col in df1.columns:
        
    #     if is_id_column(col):
    #         key_cols.append(col)
    #         continue
    #     series = df1[col].dropna().astype(str)

    #     # Detect datetime-like
    #     # if series.apply(lambda x: _is_date_like(x)).any():
    #     #     key_cols.append(col)
    #     #     continue

    #     # Detect numeric
    #     numeric_count = sum(is_a_number(x) for x in series)
    #     if numeric_count / max(len(series), 1) > 0.9:  # mostly numeric
    #         numeric_cols.append(col)
    #     else:
    #         key_cols.append(col)
    
    # for col in df1.columns:
    #     series = df1[col].dropna()

    #     numeric_count = series.apply(lambda x: is_a_number(x)).sum()
    #     if numeric_count / max(len(series), 1) > 0.9:
    #         numeric_cols.append(col)
    #         continue

    #     if series.astype(str).apply(lambda x: _is_date_like(x)).any():
    #         key_cols.append(col)
    #         continue

    #     key_cols.append(col)
    #####################################################
    for col in df1.columns:
        series = df1[col].dropna()
        
        if is_id_column(col):
            key_cols.append(col)
            continue

        numeric_count = series.apply(lambda x: is_a_number(x)).sum()
        if numeric_count / max(len(series), 1) > 0.9:
            numeric_cols.append(col)
            continue

        if series.astype(str).apply(lambda x: _is_date_like(x)).any():
            key_cols.append(col)
            continue

        key_cols.append(col)

    if not key_cols:
        errors.append(f'FAIL: No key (string/date) columns found in {sheet_name}')
        return total, []

    if not numeric_cols:
        errors.append(f'FAIL: No numeric columns found in {sheet_name}')
        return total, []

    if key_columns:
        key_cols = key_columns

    short_path1 = os.path.basename(file_path1)
    short_path2 = os.path.basename(file_path2)

    merged = df1.merge(df2, on=key_cols, how='outer', suffixes=('_1', '_2'), indicator=True)

    differences = []
    highlighted = []

    for idx, row in merged.iterrows():
        if row['_merge'] == 'both':
            numeric_diff_found = False
            for col in numeric_cols:
                val1 = row.get(f"{col}_1")
                val2 = row.get(f"{col}_2")

                try:
                    n1 = float(val1)
                except:
                    n1 = None
                try:
                    n2 = float(val2)
                except:
                    n2 = None

                if n1 is None and n2 is None:
                    continue

                if n1 is None or n2 is None or round_number(n1, decimal) != round_number(n2, decimal):
                    numeric_diff_found = True
                    diff = (n2 - n1) if (n1 is not None and n2 is not None) else None

                    differences.append([tuple(row[k] for k in key_cols), col, (val1, val2), diff])
                    highlighted.append({
                        'row_index': idx,
                        'key_values': tuple(row[k] for k in key_cols),
                        'column': col,
                        f'value_{short_path1}': val1,
                        f'value_{short_path2}': val2,
                        'difference': diff,
                        'match': 'FAIL'
                    })

                    total['number_fail'] += 1
                    if diff is not None:
                        total['sum_value_differences'] += abs(diff)
                        total['max_difference'] = max(total['max_difference'], abs(diff))
            if not numeric_diff_found:
                total['pass'] += 1
        else:
            key_vals = tuple(row.get(k, None) for k in key_cols)
            which = 'left' if row['_merge'] == 'left_only' else 'right'
            missing_side = short_path2 if which == 'left' else short_path1
            existing_side = short_path1 if which == 'left' else short_path2

            differences.append([key_vals, f'ROW_MISSING_IN_{missing_side}', f'Only in {existing_side}', None])
            highlighted.append({
                'row_index': idx,
                'key_values': key_vals,
                'column': None,
                f'value_{existing_side}': 'Exists',
                f'value_{missing_side}': 'Missing',
                'difference': None,
                'match': 'FAIL'
            })
            total['key_fail'] += 1
            

    total['summary_differences'] = differences
    total['total_rows'] = len(merged)
    # print("\ntotal\n")
    # for x in total:
    #     print(x)
    print("\ndifferences\n")
    for x in differences:
        print(x)
    # print("\nhighlighted\n")
    # for x in highlighted:
    #     print(x)
    return total, highlighted





# from comparator_app.comparator.comparator_utils import check_headers, round_number, is_a_number
# import pandas as pd
# import os

# def compare_table_by_merged(file_name,
#                                     file_path1,
#                                     file_path2,
#                                     sheet_name,
#                                     df1, df2, config,
#                                     key_columns=None):

#     errors = config.get('errors', [])
#     decimal = config.get('decimal', 5)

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

#     # Check headers
#     total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

#     # Detect string columns
#     string_cols = [col for col in df1.columns if not all(is_a_number(v) for v in df1[col])]
#     if not string_cols:
#         errors.append(f'FAIL: No string columns found in {sheet_name}')
#         return total, []
    
#     if key_columns is None:
#         key_columns = df1.columns.tolist()
    
#     short_path1 = os.path.join(*file_path1.split(os.sep)[-2:]) 
#     short_path2 = os.path.join(*file_path2.split(os.sep)[-2:])
#     # Merge dataframes
#     merged = df1.merge(df2, on=key_columns, how='outer', suffixes=(short_path1,short_path2), indicator=True)
#     differences = []
#     highlighted = []
    
#     # print(merged)


#     for idx, row in merged.iterrows():
#         if row['_merge'] == 'both':
#             # Compare non-key columns
#             for col in df1.columns:
#                 if col not in key_columns:
#                     val1 = row.get(f"{col}{short_path1}")
#                     val2 = row.get(f"{col}{short_path2}")

#                     if pd.isna(val1) and pd.isna(val2):
#                         continue

#                     if val1 != val2:
#                         key_vals = tuple(row[k] for k in key_columns)
#                         try:
#                             exact_diff = val2 - val1
#                         except:
#                             exact_diff = None

#                         differences.append([key_vals, col, (val1, val2), exact_diff])
#                         highlighted.append({
#                             'row_index': idx,
#                             'key_values': key_vals,
#                             'column': col,
#                             f'value_{short_path1}': val1,
#                             f'value_{short_path2}': val2,
#                             'difference': exact_diff,
#                             'match': 'FAIL'
#                         })
#                         total['number_fail'] += 1
#                         if exact_diff is not None:
#                             total['sum_value_differences'] += abs(exact_diff)
#                             total['max_difference'] = max(total['max_difference'], abs(exact_diff))
#         else:

#             key_vals = tuple(row[k] for k in key_columns if k in row)
            
            
            
#             if row['_merge'] == 'left_only':
#                 differences.append([key_vals, f'ROW_MISSING_IN_{short_path2}', f'Only in {short_path1}', None])
#                 highlighted.append({
#                     'row_index': idx,
#                     'key_values': key_vals,
#                     'column': None,
#                     f'value_{short_path1}': 'Exists',
#                     f'value_{short_path2}': 'Missing',
#                     'difference': None,
#                     'match': 'FAIL'
#                 })
#                 total['number_fail'] += 1
#             else:
#                 differences.append([key_vals, f'ROW_MISSING_IN_{short_path1}', f'Only in {short_path2}', None])
#                 highlighted.append({
#                     'row_index': idx,
#                     'key_values': key_vals,
#                     'column': None,
#                     f'value_{short_path1}': 'Missing',
#                     f'value_{short_path2}': 'Exists',
#                     'difference': None,
#                     'match': 'FAIL'
#                 })
#                 total['number_fail'] += 1
    
#     total['summary_differences'] = differences
#     total['total_rows'] = len(merged)
    
#     print(merged)
#     print('\nhighlighted\n')
#     for x in highlighted:
#         print(x)
        
#     print('\ndifferences\n')
#     for x in differences:
#         print(x)
        
#     print('\ntotal\n')
#     for x in total:
#         print(x)
    
    

#     return total, highlighted

# # import pandas as pd

# # def compare_excel_files_detailed_with_diff(file1, file2, key_columns=None):
# #     """
# #     Compare two Excel files and return a list of differences.
# #     Each element: [key_values, column_name, (value_in_file1, value_in_file2), exact_difference]
# #     """
# #     df1 = pd.read_excel(file1)
# #     df2 = pd.read_excel(file2)

# #     if key_columns is None:
# #         key_columns = df1.columns.tolist()

# #     merged = df1.merge(df2, on=key_columns, how='outer', suffixes=('_file1', '_file2'), indicator=True)

# #     differences = []

# #     for idx, row in merged.iterrows():
# #         if row['_merge'] == 'both':
# #             for col in df1.columns:
# #                 if col not in key_columns:
# #                     val1 = row[f"{col}_file1"]
# #                     val2 = row[f"{col}_file2"]

# #                     if pd.isna(val1) and pd.isna(val2):
# #                         continue

# #                     if val1 != val2:
# #                         key_vals = tuple(row[k] for k in key_columns)
# #                         try:
# #                             exact_diff = val2 - val1
# #                         except:
# #                             exact_diff = None
# #                         differences.append([key_vals, col, (val1, val2), exact_diff])
# #         else:
# #             # Entire row only in one file
# #             key_vals = tuple(row[k] for k in key_columns)
# #             if row['_merge'] == 'left_only':
# #                 differences.append([key_vals, 'ROW_MISSING_IN_FILE2', 'Only in File 1', None])
# #             else:
# #                 differences.append([key_vals, 'ROW_MISSING_IN_FILE1', 'Only in File 2', None])

# #     # Print nicely
# #     print(f"/nTotal differences found: {len(differences)}/n")
# #     for diff in differences:
# #         print(diff)

# #     return differences

# # # Example usage:
# # differences = compare_excel_files_detailed_with_diff(
# #     "C:/Users/15717/Desktop/test_comparation value/New folder1/generated_realistic_table.xlsx",
# #     "C:/Users/15717/Desktop/test_comparation value/New folder2/generated_realistic_table.xlsx"
# # )


# # compare_excel_files_detailed_with_diff(
# #     "C:/Users/15717/Desktop/zipTest/folder_2/banana_quality_dataset.xlsx",
# #     "C:/Users/15717/Desktop/zipTest/folder_1/banana_quality_dataset.xlsx"
# # )


# def compare_table_by_sorted_strings(file_name,
#                                     file_path1,
#                                     file_path2,
#                                     sheet_name,
#                                     df1, df2, config,
#                                     key_columns=None):

#     errors = config.get('errors', [])
#     decimal = config.get('decimal', 5)
#     # print(decimal)

#     total = {
#         'number_fail': 0,
#         'key_fail': 0,  # string values
#         'pass': 0,
#         'total_rows': 0,
#         'sum_value_differences': 0,
#         'max_difference': 0,
#         'max': 0,
#         'missed_headers': 0,
#         'summary_differences': []
#     }

#     total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

#     string_cols = [col for col in df1.columns if not all(is_a_number(v) for v in df1[col])]
#     if not string_cols:
#         errors.append(f'FAIL: No string columns found in {sheet_name}')
#         return total, []
    
#     if key_columns is None:
#         key_columns = df1.columns.tolist()

#     merged = df1.merge(df2, on=key_columns, how='outer', suffixes=('_file1', '_file2'), indicator=True)
#     differences = []
#     highlighted = []
#     for idx, row in merged.iterrows():
#         if row['_merge'] == 'both':
#             for col in df1.columns:
#                 if col not in key_columns:
#                     val1 = row[f"{col}_file1"]
#                     val2 = row[f"{col}_file2"]

#                     if pd.isna(val1) and pd.isna(val2):
#                         continue

#                     if val1 != val2:
#                         key_vals = tuple(row[k] for k in key_columns)
#                         try:
#                             exact_diff = val2 - val1
#                         except:
#                             exact_diff = None
#                         # differences.append([key_vals, col, (val1, val2), exact_diff])
#                                     differences.append({
#                                         'row_index': i,
#                                         f'original_row_{source_file}': original_index,
#                                         'value_file1': row_result if source_file == "file1" else [],
#                                         'value_file2': row_result if source_file == "file2" else [],
#                                         'difference': ["MISSING ROW"],
#                                     'max_diff': None
#                                     })

#                                     highlighted.append({
#                                         'row_index': i,
#                                         f'original_row_{source_file}': original_index,
#                                         'value_file1': row_result if source_file == "file1" else [],
#                                         'value_file2': row_result if source_file == "file2" else [],
#                                         'match': 'FAIL',
#                                         'difference': ["MISSING ROW"],
#                                         'max_diff': None
#                                     })
#         else:
#             # Entire row only in one file
#             key_vals = tuple(row[k] for k in key_columns)
#             if row['_merge'] == 'left_only':
#                 differences.append([key_vals, 'ROW_MISSING_IN_FILE2', 'Only in File 1', None])
#                 errors.append(f'FAIL: Error comparing row {i} in {sheet_name}: {e}')
#             else:
#                 differences.append([key_vals, 'ROW_MISSING_IN_FILE1', 'Only in File 2', None])
    
#     total['summary_differences'] = differences
    
#     return total, highlighted
#     # differences = []
    # highlighted = []
    
    
    # len1 = len(df1_sorted)
    # len2 = len(df2_sorted)


    # if len1 != len2:
    #     errors.append(f'ERROR: {file_name} - number of rows mismatch ({len1} vs {len2})')
        
    #     longer_df = df1_sorted if len1 > len2 else df2_sorted
    #     shorter_len = min(len1, len2)
    #     source_file = "file1" if len1 > len2 else "file2"

    #     for i in range(shorter_len, len(longer_df)):
    #         row = longer_df.iloc[i]
    #         row_result = [str(val).strip() for col, val in row.items() if col != 'original_index']
    #         original_index = int(row.get('original_index', -1))

    #         differences.append({
    #             'row_index': i,
    #             f'original_row_{source_file}': original_index,
    #             'value_file1': row_result if source_file == "file1" else [],
    #             'value_file2': row_result if source_file == "file2" else [],
    #             'difference': ["MISSING ROW"],
    #             'max_diff': None
    #         })

    #         highlighted.append({
    #             'row_index': i,
    #             f'original_row_{source_file}': original_index,
    #             'value_file1': row_result if source_file == "file1" else [],
    #             'value_file2': row_result if source_file == "file2" else [],
    #             'match': 'FAIL',
    #             'difference': ["MISSING ROW"],
    #             'max_diff': None
    #         })
            
    #         if len1 < len2:
    #             padding = pd.DataFrame([{col: '' for col in df1_sorted.columns}], index=[0] * (len2 - len1))
    #             df1_sorted = pd.concat([df1_sorted, padding], ignore_index=True)
    #         elif len2 < len1:
    #             padding = pd.DataFrame([{col: '' for col in df2_sorted.columns}], index=[0] * (len1 - len2))
    #             df2_sorted = pd.concat([df2_sorted, padding], ignore_index=True)

    # # max_rows = max(len(df1_sorted), len(df2_sorted))
    # max_rows = max(len1, len2)
    
    # key_difference = []
    # number_difference = []
    # differences = []
    # highlighted = []

    # for i in range(max_rows):
    #     total['total_rows'] += 1
    #     try:
    #         row1 = df1_sorted.iloc[i] if i < len(df1_sorted) else pd.Series(dtype=object)
    #         row2 = df2_sorted.iloc[i] if i < len(df2_sorted) else pd.Series(dtype=object)
            
    #         print("row1:    ",row1)
    #         print("row2:    ",row2)


    #         match_status_val = 'PASS'
    #         key_difference = []
    #         number_difference = []
    #         difference = []
    #         max_diff = 0

    #         row_result1 = []
    #         row_result2 = []

    #         string_mismatch_found = False

    #         for col in df1.columns:
    #             if col == 'original_index':
    #                 continue  # Skip this helper column

    #             val1 = row1.get(col, '')
    #             val2 = row2.get(col, '')

    #             if is_a_number(val1) and is_a_number(val2):
    #                 val1 = round_number(val1, decimal)
    #                 val2 = round_number(val2, decimal)
    #                 diff = round_number(abs(val2 - val1), decimal)

    #                 if diff > 10 ** -decimal:
    #                     match_status_val = 'FAIL'
    #                     difference.append(val2 - val1)
    #                     max_diff = max(max_diff, diff)
    #                     total['sum_value_differences'] += diff

    #                 row_result1.append(val1)
    #                 row_result2.append(val2)

    #             else:
    #                 val1_str = str(val1).strip()
    #                 val2_str = str(val2).strip()
    #                 row_result1.append(val1_str)
    #                 row_result2.append(val2_str)

    #                 if val1_str != val2_str:
    #                     match_status_val = 'FAIL'
    #                     difference.append(f"'{val1_str}' vs '{val2_str}'")
    #                     string_mismatch_found = True
                        
    #         # print("row_result1: ",row_result1)
    #         # print("row_result2: ",row_result2)

    #         if match_status_val == 'PASS':
    #             total['pass'] += 1
    #         else:
    #             total['number_fail'] += 1
    #             total['max_difference'] = max(total['max_difference'], max_diff)
    #             total['max'] = max(total['max'], max_diff)
    #             if string_mismatch_found:
    #                 total['key_fail'] += 1

    #             differences.append({
    #                 'row_index': i,
    #                 'original_row_file1': int(row1.get('original_index', -1)),
    #                 'original_row_file2': int(row2.get('original_index', -1)),
    #                 'value_file1': row_result1,
    #                 'value_file2': row_result2,
    #                 'difference': difference,
    #                 'max_diff': max_diff
    #             })

    #         highlighted.append({
    #             'row_index': i,
    #             'original_row_file1': int(row1.get('original_index', -1)),
    #             'original_row_file2': int(row2.get('original_index', -1)),
    #             'value_file1': row_result1,
    #             'value_file2': row_result2,
    #             'match': match_status_val,
    #             'difference': difference,
    #             'max_diff': max_diff
    #         })

        # except Exception as e:
        #     errors.append(f'FAIL: Error comparing row {i} in {sheet_name}: {e}')

    # total['summary_differences'] = differences
    
    # return total, highlighted

# def compare_table_by_sorted_strings(file_name,
#                                     file_path1,
#                                     file_path2,
#                                     sheet_name,
#                                     df1, df2, config):

#     errors = config.get('errors', [])
#     decimal = config.get('decimal', 5)
#     # print(decimal)

#     total = {
#         'number_fail': 0,
#         'key_fail': 0,  # string values
#         'pass': 0,
#         'total_rows': 0,
#         'sum_value_differences': 0,
#         'max_difference': 0,
#         'max': 0,
#         'missed_headers': 0,
#         'summary_differences': []
#     }

#     total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

#     string_cols = [col for col in df1.columns if not all(is_a_number(v) for v in df1[col])]
#     if not string_cols:
#         errors.append(f'FAIL: No string columns found in {sheet_name}')
#         return total, []
    
#     # print("string_cols\n\n\n",string_cols)

#     df1 = df1.copy()
#     df2 = df2.copy()
#     df1['original_index'] = df1.index
#     df2['original_index'] = df2.index

#     df1_sorted = df1.sort_values(by=string_cols).reset_index(drop=True)
#     df2_sorted = df2.sort_values(by=string_cols).reset_index(drop=True)
    
    
#     for x in df1_sorted:
#         print("df1_sorted:   ",x)
        
#     for x in df2_sorted:
#         print("df2_sorted:   ",x)

#     differences = []
#     highlighted = []
    
    
#     len1 = len(df1_sorted)
#     len2 = len(df2_sorted)


#     if len1 != len2:
#         errors.append(f'ERROR: {file_name} - number of rows mismatch ({len1} vs {len2})')
        
#         longer_df = df1_sorted if len1 > len2 else df2_sorted
#         shorter_len = min(len1, len2)
#         source_file = "file1" if len1 > len2 else "file2"

#         for i in range(shorter_len, len(longer_df)):
#             row = longer_df.iloc[i]
#             row_result = [str(val).strip() for col, val in row.items() if col != 'original_index']
#             original_index = int(row.get('original_index', -1))

#             differences.append({
#                 'row_index': i,
#                 f'original_row_{source_file}': original_index,
#                 'value_file1': row_result if source_file == "file1" else [],
#                 'value_file2': row_result if source_file == "file2" else [],
#                 'difference': ["MISSING ROW"],
#                 'max_diff': None
#             })

#             highlighted.append({
#                 'row_index': i,
#                 f'original_row_{source_file}': original_index,
#                 'value_file1': row_result if source_file == "file1" else [],
#                 'value_file2': row_result if source_file == "file2" else [],
#                 'match': 'FAIL',
#                 'difference': ["MISSING ROW"],
#                 'max_diff': None
#             })
            
#             if len1 < len2:
#                 padding = pd.DataFrame([{col: '' for col in df1_sorted.columns}], index=[0] * (len2 - len1))
#                 df1_sorted = pd.concat([df1_sorted, padding], ignore_index=True)
#             elif len2 < len1:
#                 padding = pd.DataFrame([{col: '' for col in df2_sorted.columns}], index=[0] * (len1 - len2))
#                 df2_sorted = pd.concat([df2_sorted, padding], ignore_index=True)

#     # max_rows = max(len(df1_sorted), len(df2_sorted))
#     max_rows = max(len1, len2)
    
#     # key_difference = []
#     # number_difference = []
#     # differences = []
#     # highlighted = []

#     for i in range(max_rows):
#         total['total_rows'] += 1
#         try:
#             row1 = df1_sorted.iloc[i] if i < len(df1_sorted) else pd.Series(dtype=object)
#             row2 = df2_sorted.iloc[i] if i < len(df2_sorted) else pd.Series(dtype=object)
            
#             print("row1:    ",row1)
#             print("row2:    ",row2)


#             match_status_val = 'PASS'
#             key_difference = []
#             number_difference = []
#             difference = []
#             max_diff = 0

#             row_result1 = []
#             row_result2 = []

#             string_mismatch_found = False

#             for col in df1.columns:
#                 if col == 'original_index':
#                     continue  # Skip this helper column

#                 val1 = row1.get(col, '')
#                 val2 = row2.get(col, '')

#                 if is_a_number(val1) and is_a_number(val2):
#                     val1 = round_number(val1, decimal)
#                     val2 = round_number(val2, decimal)
#                     diff = round_number(abs(val2 - val1), decimal)

#                     if diff > 10 ** -decimal:
#                         match_status_val = 'FAIL'
#                         difference.append(val2 - val1)
#                         max_diff = max(max_diff, diff)
#                         total['sum_value_differences'] += diff

#                     row_result1.append(val1)
#                     row_result2.append(val2)

#                 else:
#                     val1_str = str(val1).strip()
#                     val2_str = str(val2).strip()
#                     row_result1.append(val1_str)
#                     row_result2.append(val2_str)

#                     if val1_str != val2_str:
#                         match_status_val = 'FAIL'
#                         difference.append(f"'{val1_str}' vs '{val2_str}'")
#                         string_mismatch_found = True
                        
#             # print("row_result1: ",row_result1)
#             # print("row_result2: ",row_result2)

#             if match_status_val == 'PASS':
#                 total['pass'] += 1
#             else:
#                 total['number_fail'] += 1
#                 total['max_difference'] = max(total['max_difference'], max_diff)
#                 total['max'] = max(total['max'], max_diff)
#                 if string_mismatch_found:
#                     total['key_fail'] += 1

#                 differences.append({
#                     'row_index': i,
#                     'original_row_file1': int(row1.get('original_index', -1)),
#                     'original_row_file2': int(row2.get('original_index', -1)),
#                     'value_file1': row_result1,
#                     'value_file2': row_result2,
#                     'difference': difference,
#                     'max_diff': max_diff
#                 })

#             highlighted.append({
#                 'row_index': i,
#                 'original_row_file1': int(row1.get('original_index', -1)),
#                 'original_row_file2': int(row2.get('original_index', -1)),
#                 'value_file1': row_result1,
#                 'value_file2': row_result2,
#                 'match': match_status_val,
#                 'difference': difference,
#                 'max_diff': max_diff
#             })

#         except Exception as e:
#             errors.append(f'FAIL: Error comparing row {i} in {sheet_name}: {e}')

#     total['summary_differences'] = differences
    
#     # print(highlighted)
#     return total, highlighted


# from comparator_app.comparator.comparator_utils import check_headers, round_number, is_a_number
# import pandas as pd


# def compare_table_by_sorted_strings(file_name,
#                                     file_path1,
#                                     file_path2,
#                                     sheet_name,
#                                     df1, df2, config):

#     errors = config.get('errors', [])
#     decimal = config.get('decimal', 5)

#     total = {
#         'number_fail': 0,
#         'pass': 0,
#         'total_rows': 0,
#         'sum_value_differences': 0,
#         'max_difference': 0,
#         'max': 0,
#         'missed_headers': 0,
#         'summary_differences': []
#     }

#     # Header check
#     total['missed_headers'] = check_headers(df1, df2, file_path1, file_path2, sheet_name, errors)

#     # Identify string columns
#     string_cols = [col for col in df1.columns if not all(is_a_number(v) for v in df1[col])]
#     if not string_cols:
#         errors.append(f'FAIL: No string columns found in {sheet_name}')
#         return total, []

#     # Sort by all string columns
#     df1_sorted = df1.sort_values(by=string_cols).reset_index(drop=True)
#     df2_sorted = df2.sort_values(by=string_cols).reset_index(drop=True)

#     if len(df1_sorted) != len(df2_sorted):
#         errors.append(f'ERROR: {file_name} - number of rows mismatch ({len(df1_sorted)} vs {len(df2_sorted)})')

#     max_rows = max(len(df1_sorted), len(df2_sorted))
#     differences = []
#     highlighted = []

#     for i in range(max_rows):
#         total['total_rows'] += 1
#         try:
#             row1 = df1_sorted.iloc[i] if i < len(df1_sorted) else pd.Series(dtype=object)
#             row2 = df2_sorted.iloc[i] if i < len(df2_sorted) else pd.Series(dtype=object)

#             match_status_val = 'PASS'
#             difference = []
#             max_diff = 0

#             row_result1 = []
#             row_result2 = []

#             for col in df1.columns:
#                 val1 = row1.get(col, '')
#                 val2 = row2.get(col, '')

#                 if is_a_number(val1) and is_a_number(val2):
#                     val1 = round_number(val1, decimal)
#                     val2 = round_number(val2, decimal)
#                     diff = round_number(abs(val2 - val1), decimal)

#                     if diff > 10 ** -decimal:
#                         match_status_val = 'FAIL'
#                         difference.append(val2 - val1)
#                         max_diff = max(max_diff, diff)
#                         total['sum_value_differences'] += diff
#                     row_result1.append(val1)
#                     row_result2.append(val2)
#                 else:
#                     if str(val1).strip() != str(val2).strip():
#                         match_status_val = 'FAIL'
#                         difference.append(f"'{val1}' vs '{val2}'")
#                     row_result1.append(str(val1).strip())
#                     row_result2.append(str(val2).strip())

#             if match_status_val == 'PASS':
#                 total['pass'] += 1
#             else:
#                 total['number_fail'] += 1
#                 total['max_difference'] = max(total['max_difference'], max_diff)
#                 total['max'] = max(total['max'], max_diff)

#                 differences.append({
#                     'row_index': i,
#                     'value_file1': row_result1,
#                     'value_file2': row_result2,
#                     'difference': difference,
#                     'max_diff': max_diff
#                 })

#             highlighted.append({
#                 'row_index': i,
#                 'value_file1': row_result1,
#                 'value_file2': row_result2,
#                 'match': match_status_val,
#                 'difference': difference,
#                 'max_diff': max_diff
#             })

#         except Exception as e:
#             errors.append(f'FAIL: Error comparing row {i} in {sheet_name}: {e}')

#     total['summary_differences'] = differences
#     return total, highlighted
