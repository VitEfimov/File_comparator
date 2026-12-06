# # import speedtest

# # st = speedtest.Speedtest()
# # st.get_best_server()

# # download = st.download() / 1_000_000
# # upload = st.upload() / 1_000_000

# # print(f"Download: {download:.2f} Mb/s")
# # print(f"Upload: {upload:.2f} Mb/s")
# # import re

# # def is_a_number(value):
# #     return bool(re.fullmatch(r'-?\d+(\.\d+)?', str(value).strip()))

# # dictin1 = ("row",1,2,3)
# # dictin2 = ('bow',4,5,6)
# # dictin3 = ('row',8,7)

# # d = [dictin1, dictin2, dictin3]

# # new_dict = []

# # seen_keys = set() 
        
# # for each in d:
# #     for x in each:
# #         row_dictionary = {'key': [], 'values': []}
# #         each_str = str(x).strip()
# #         if is_a_number(each_str):
# #                         row_dictionary['values'].append(float(each_str) if '.' in each_str else int(each_str))
# #         elif each_str not in new_dict:
# #             row_dictionary['key'].append(each_str)
# #             # seen_keys.add(each_str)
# #         else:
# #             row_dictionary['key'].append(each_str)
# #     new_dict.append(row_dictionary)


# # print(new_dict)


# # dictin1 = ("row", 1, 2, 3)
# # dictin2 = ("bow", 4, 5, 6)
# # dictin3 = ("row", 8, 7)

# # import re

# # def is_a_number(value):
# #     return bool(re.fullmatch(r'-?\d+(\.\d+)?', str(value).strip()))

# # d = [dictin1, dictin2, dictin3]

# # new_dict = []

# # for each in d:
# #     row_dictionary = {'key': [], 'values': []}
# #     seen_keys = set()  # unique within the row

# #     for x in each:
# #         each_str = str(x).strip()
# #         if is_a_number(each_str):
# #             row_dictionary['values'].append(float(each_str) if '.' in each_str else int(each_str))
# #         elif each_str not in seen_keys:
# #             row_dictionary['key'].append(each_str)
# #             seen_keys.add(each_str)
    
# #     new_dict.append(row_dictionary)

# # print(new_dict)

# import re

# def is_a_number(value):
#     return bool(re.fullmatch(r'-?\d+(\.\d+)?', str(value).strip()))

# dictin1 = ("row", 1, 2, 3)
# dictin2 = ("bow", 4, 5, 6)
# dictin3 = ("row", 8, 7)

# d = [dictin1, dictin2, dictin3]

# new_dict = []

# for each in d:
#     row_dictionary = {'key': [], 'values': []}
#     seen_keys = set()

#     for x in each:
#         each_str = str(x).strip()
#         if is_a_number(each_str):
#             row_dictionary['values'].append(float(each_str) if '.' in each_str else int(each_str))
#         elif each_str not in seen_keys:
#             row_dictionary['key'].append(each_str)
#             seen_keys.add(each_str)

#     # 🧩 Check if we already have a dict with the same key
#     existing = next((item for item in new_dict if item['key'] == row_dictionary['key']), None)
#     if existing:
#         # Append numeric values to existing dictionary
#         existing['values'].extend(row_dictionary['values'])
#     else:
#         # Otherwise add a new record
#         new_dict.append(row_dictionary)

# print(new_dict)

from comparator_utils import is_a_number
print(is_a_number('1570'))  # → True
print(is_a_number(' 1588 '))  # → True
print(is_a_number('\r1715\n'))  # → True
print(is_a_number('Anthe'))  # → False
print(is_a_number(''))  # → False