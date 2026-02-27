from curses.ascii import isdigit

import pdfplumber
from typing import NamedTuple
import re
import glob
import sys
import os

if len(sys.argv) < 2:
    print("Usage: python filename_fix.py {papers_path}")
    sys.exit()

papers_path = sys.argv[1]
if not os.path.isdir(papers_path):
    print("Directory {} not found".format(papers_path))
    sys.exit()


# Winter Session Files
original_filenames = []
original_filenames.extend(glob.glob(papers_path + "*.pdf"))
print("There are {} files for winter session files".format(len(original_filenames)))


for original_filename in original_filenames:
    regexMatch = re.search('(.*)_(.*)_(.*)_([124])([12])(.pdf)', original_filename)
    if regexMatch is None:
        print("Error: Filename {} did not match".format(original_filenames))
        sys.exit()
    new_filename = regexMatch.group(1) + "_P" +  regexMatch.group(4) + "_" + regexMatch.group(2) + "_" + regexMatch.group(5)+"_" + regexMatch.group(3)+ regexMatch.group(6)
    os.rename(original_filename, new_filename)
    # print("New filename {}".format(new_filename))






#
# # Winter Session Files
# original_filenames = []
# original_filenames.extend(glob.glob(papers_path + "*_w*.pdf"))
# print("There are {} files for winter session files".format(len(original_filenames)))
#
# for original_filename in original_filenames:
#     regexMatch = re.search('(.*)_w([0-9]+)(.*)', original_filename)
#     if regexMatch is None:
#         print("Error: Filename {} did not match".format(original_filenames))
#         sys.exit()
#     new_filename = regexMatch.group(1) + "_" + regexMatch.group(2) + "w" + regexMatch.group(3)
#     os.rename(original_filename, new_filename)
#
#
#
# # Summer Session Files
# original_filenames = []
# original_filenames.extend(glob.glob(papers_path + "*_s*.pdf"))
# print("There are {} files for summer session files".format(len(original_filenames)))
#
# for original_filename in original_filenames:
#     regexMatch = re.search('(.*)_s([0-9]+)(.*)', original_filename)
#     if regexMatch is None:
#         print("Error: Filename {} did not match".format(original_filenames))
#         sys.exit()
#     new_filename = regexMatch.group(1) + "_" + regexMatch.group(2) + "s" + regexMatch.group(3)
#     os.rename(original_filename, new_filename)
