import re


def display_welcome_message():
    print("Welcome!")
    print("This program expects one, two or three arguments\n")
    print("EXAM_CODE : Cambridge Official Subject Code")
    print("EXAM_YEAR : Two Digit Year of Exam (2015-2025)")
    print("SESSION : optional w, s Exam Session\n")

    print("Example 1: python3 main.py 5070 25 s")
    print("Example 2: python3 main.py 5070 25 w")
    print("Example 3: python3 main.py 5070 25\n")

def validate_input_arguments(arguments):
    if len(arguments) < 3:
        return True, "Error: Not enough arguments!"

    exam_code = arguments[1]
    if not (len(exam_code) == 4  and exam_code.isdigit()):
        return True, "Invalid exam code!"

    regexMatch = re.search('p([0-9])', arguments[-1], re.IGNORECASE)
    if regexMatch is None:
        return True, "Missing paper number! i.e. p2"


    if len(arguments) > 3 and not( len(arguments[2]) == 2 and arguments[2].isdigit()):
        return True, "Invalid exam year!"

    if len(arguments) > 4 and not (len(arguments[3]) == 1 and arguments[3] in ["w", "s"]):
        return True, "Invalid exam session!"

    return False, None


def extract_input_arguments(arguments):
    exam_code = arguments[1]
    exam_year = ""
    session = ""
    paper_number = ""

    if len(arguments) > 3:
        exam_year = arguments[2]

    if len(arguments) > 4:
        session = arguments[3]

    paper_number = re.search('p([0-9])', arguments[-1], re.IGNORECASE).group(1)

    return exam_code, exam_year, session, paper_number