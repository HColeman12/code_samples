import argparse
import re


def format_blocks(text, indent="    "):
    # Put column names between SELECT and FROM on new lines and indent them
    def replace_selected(match):
        select_kw = match.group(1)  # "SELECT"
        columns_raw = match.group(2)  # Everything between SELECT and FROM
        from_kw = match.group(3)  # "FROM"

        # Split on commas outside of parentheses (e.g. COALESCE(a, b) stays together)
        columns = []
        current = []
        paren_depth = 0

        for char in columns_raw:
            if char == "(":
                paren_depth += 1
                current.append(char)
            elif char == ")":
                paren_depth = max(0, paren_depth - 1)
                current.append(char)
            elif char == "," and paren_depth == 0:
                columns.append("".join(current).strip())
                current = []
            else:
                current.append(char)

        if current:
            columns.append("".join(current).strip())

        # Remove any empty entries and format each column on an indented line
        columns = [col for col in columns if col]
        formatted_columns = f",\n{indent}".join(columns)

        return f"{select_kw}\n{indent}{formatted_columns}\n{from_kw}"

    # Non-Greed to match SELECT ... FROM across multiple lines
    pattern = r"\b(SELECT)\b(.*?)\b(FROM)\b"
    return re.sub(
        pattern, replace_selected, text, flags=re.IGNORECASE | re.DOTALL
    )


# Check for 'for each row' in triggers
def check_triggers(text):
    lines = text.splitlines()
    warnings = []

    for index, line in enumerate(lines):
        if re.search(r"\bcreate trigger\b", line, flags=re.IGNORECASE):
            window = "\n".join(lines[index : index + 6])
            if not re.search(r"\bfor each row\b", window, flags=re.IGNORECASE):
                line_number = index + 1
                warnings.append(
                    f"Note: Did you forget to add 'for each row' after creating a trigger on line {line_number}?"
                )

    return warnings


def format_text_file(
    input_path, output_path, target_words, newline_phrases
):
    with open(input_path, "r", encoding="utf-8") as file:
        text = file.read()

    # Capitalize selected keywords
    if target_words:
        word_pattern = (
            r"\b(" + "|".join(re.escape(w) for w in target_words) + r")\b"
        )
        text = re.sub(
            word_pattern, lambda m: m.group(0).upper(), text, flags=re.IGNORECASE
        )

    # Push selected phrases onto a new line with a blank line above them
    if newline_phrases:
        phrase_pattern = (
            r"(?<!^)[ \t\r\n]*(\b(?:"
            + "|".join(re.escape(p) for p in newline_phrases)
            + r")\b)"
        )
        text = re.sub(phrase_pattern, r"\n\n\1", text, flags=re.IGNORECASE)

        text = re.sub(
            r"^[ \t]+(\b(?:"
            + "|".join(re.escape(p) for p in newline_phrases)
            + r")\b)",
            r"\1",
            text,
            flags=re.IGNORECASE,
        )

    # Format SELECT ... FROM column lists
    text = format_blocks(text)

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(text)

    if input_path == output_path:
        print(f"Done! Overwrote '{output_path}'.")
    else:
        print(f"Done! Updated text saved to '{output_path}'.")

    # Check for triggers missing 'for each row'
    for warning in check_triggers(text):
        print(warning)


if __name__ == "__main__":
    # set up accepting args and help menu
    parser = argparse.ArgumentParser(
        description="Capitalize words and format SQL/text files."
    )
    parser.add_argument("input_filename", help="Path to the input text file")
    # if second arg (output file) is not given, overwrite the input file
    parser.add_argument(
        "output_filename",
        nargs="?",
        default=None,
        help="Optional path to save the updated file (overwrites input if omitted)",
    )
    args = parser.parse_args()

    output_file = args.output_filename or args.input_filename

    words_to_capitalize = [
        "alter",
        "between",
        "case",
        "check",
        "create",
        "desc",
        "distinct",
        "drop",
        "for each row",
        "insert",
        "into",
        "order by",
        "select",
        "from",
        "where",
        "table",
        "trigger",
    ]

    phrases_for_blank_line = [
        "create table",
        "alter table",
        "drop table",
        "create trigger",
    ]

    format_text_file(
        args.input_filename,
        output_file,
        words_to_capitalize,
        phrases_for_blank_line,
    )

