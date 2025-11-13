import csv
import re
import sys
import math
import os
from difflib import unified_diff

# --- Static Feature Extraction ---

def is_pure_comment(line):
    stripped = line.strip()
    return stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*') or stripped.startswith('*/')

def separate_code_and_comment(line):
    comment_start = line.find("//")
    if comment_start != -1:
        code = line[:comment_start].strip()
        comment = line[comment_start:].strip()
        return code, comment
    return line.strip(), ''

def extract_features(line, current_depth=0):
    features = {}
    features['is_comment'] = int(is_pure_comment(line))
    if features['is_comment'] == 1:
        zero_keys = [
            'ast_node_type', 'contains_arithmetic_expression', 'contains_logical_operator',
            'contains_magic_number', 'contains_multiple_conditions', 'contains_null_check',
            'contains_static', 'contains_string_literal', 'contains_synchronized',
            'contains_unary_operator', 'has_assignment', 'has_break_or_continue',
            'has_control_statement', 'has_exception_handling', 'has_method_chaining',
            'has_method_declaration', 'has_return_statement', 'has_variable_declaration',
            'halstead_bugs', 'halstead_difficulty', 'halstead_length',
            'halstead_vocabulary', 'halstead_volume', 'is_api_usage_line',
            'is_conditional_header', 'is_constructor_declaration', 'is_function_call',
            'is_in_branch', 'is_in_loop', 'is_loop_header', 'is_method_returning_value',
            'is_multiple_assignment_line', 'is_nested_method_call', 'is_switch_case',
            'is_throw_clause', 'is_type_cast', 'is_ternary_operator', 'line_length',
            'nesting_depth', 'num_binary_operations', 'num_literals', 'num_method_calls',
            'num_operands', 'num_operators', 'num_tokens', 'num_unique_identifiers'
        ]
        for key in zero_keys:
            features[key] = 0 if key != 'ast_node_type' else 'None'
        return features
    code_line, comment = separate_code_and_comment(line)
    features['ast_node_type'] = 'Other'
    features['contains_arithmetic_expression'] = int(bool(re.search(r'\w+\s*[\+\-\*/%]\s*\w+', code_line)))
    features['contains_logical_operator'] = int(bool(re.search(r'(\|\||&&|!)', code_line)))
    features['contains_magic_number'] = int(bool(re.search(r'\b\d+\b', code_line)))
    features['contains_multiple_conditions'] = int(bool(re.search(r'&&|\|\|', code_line)))
    features['contains_null_check'] = int(bool(re.search(r'\b\w+\s*(==|!=)\s*null', code_line)))
    features['contains_static'] = int('static' in code_line)
    features['contains_string_literal'] = int('"' in code_line or "'" in code_line)
    features['contains_synchronized'] = int('synchronized' in code_line)
    features['contains_unary_operator'] = int(bool(re.search(r'(\+\+|--|!)', code_line)))
    features['has_assignment'] = int('=' in code_line and '==' not in code_line and not code_line.strip().startswith('return'))
    features['has_break_or_continue'] = int('break' in code_line or 'continue' in code_line)
    features['has_control_statement'] = int(bool(re.search(r'\b(if|else|for|while|switch|case)\b', code_line)))
    features['has_exception_handling'] = int('try' in code_line or 'catch' in code_line or 'throw' in code_line)
    features['has_method_chaining'] = int(bool(re.search(r'\.\w+\(\)\.', code_line)))
    features['has_method_declaration'] = int(bool(re.search(r'\b(public|private|protected)?\s+\w+\s+\w+\s*\(', code_line)))
    features['has_return_statement'] = int('return' in code_line)
    features['has_variable_declaration'] = int(bool(re.search(r'\b(int|float|String|boolean|char|double|long|var)\b', code_line)))
    features['is_api_usage_line'] = int(bool(re.search(r'\b(java\.(util|io|net|sql))\b', code_line)))
    features['is_conditional_header'] = int(bool(re.search(r'\b(if|else if|switch)\b.*\(', code_line)))
    features['is_constructor_declaration'] = int(bool(re.search(r'\b(public|private|protected)?\s*\w+\s*\(\)', code_line)))
    features['is_function_call'] = int(bool(re.search(r'\b\w+\s*\(', code_line)))
    features['is_in_branch'] = int(bool(re.search(r'\b(if|else|switch)\b', code_line)))
    features['is_in_loop'] = int(bool(re.search(r'\b(for|while)\b', code_line)))
    features['is_loop_header'] = int(bool(re.search(r'\b(for|while)\b.*\(', code_line)))
    features['is_method_returning_value'] = int(bool(re.search(r'\w+\s*=\s*\w+\s*\(.*\)', code_line)))
    features['is_multiple_assignment_line'] = int(code_line.count('=') - 2 * code_line.count('==') > 1)
    features['is_nested_method_call'] = int(bool(re.search(r'\w+\(\w+\(\w+\(', code_line)))
    features['is_switch_case'] = int(bool(re.search(r'\b(switch|case)\b', code_line)))
    features['is_throw_clause'] = int(bool(re.search(r'\bthrows\s+\w+', code_line)))
    features['is_type_cast'] = int(bool(re.search(r'\((int|float|char|double|boolean|byte|long|\w+)\)', code_line)))
    features['is_ternary_operator'] = int(bool(re.search(r'\?.*:', code_line)))
    features['line_length'] = len(code_line)
    features['nesting_depth'] = current_depth
    features['num_binary_operations'] = len(re.findall(r'[+\-*/%=&|<>!^]{1,2}', code_line))
    features['num_literals'] = len(re.findall(r'".*?"|\'.*?\'|\b\d+\b', code_line))
    features['num_method_calls'] = len(re.findall(r'\w+\s*\(', code_line))
    features['num_operators'] = len(re.findall(r'[+\-*/%=&|<>!^]', code_line))
    features['num_operands'] = max(0, len(re.findall(r'\b\w+\b', code_line)) - features['num_operators'])
    features['num_tokens'] = len(re.findall(r'\w+|\S', code_line))
    features['num_unique_identifiers'] = len(set(re.findall(r'\b[_a-zA-Z][_a-zA-Z0-9]*\b', code_line)))
    n1 = len(set(re.findall(r'[+\-*/%=&|<>!^]', code_line)))
    n2 = len(set(re.findall(r'\b\w+\b', code_line)))
    N1 = features['num_operators']
    N2 = features['num_operands']
    vocabulary = n1 + n2
    length = N1 + N2
    volume = difficulty = bugs = 0
    if vocabulary > 0 and length > 0:
        volume = length * math.log2(vocabulary)
    if n2 > 0:
        difficulty = (n1 / 2) * (N2 / n2)
    if volume > 0:
        bugs = volume / 3000
    features['halstead_length'] = length
    features['halstead_vocabulary'] = vocabulary
    features['halstead_volume'] = round(volume, 3)
    features['halstead_difficulty'] = round(difficulty, 3)
    features['halstead_bugs'] = round(bugs, 5)
    if features['has_return_statement']:
        features['ast_node_type'] = 'ReturnStatement'
    elif features['is_loop_header']:
        features['ast_node_type'] = 'LoopStatement'
    elif features['is_conditional_header']:
        features['ast_node_type'] = 'ConditionalStatement'
    elif features['has_assignment']:
        features['ast_node_type'] = 'Assignment'
    elif features['is_function_call']:
        features['ast_node_type'] = 'MethodCall'
    return features

def get_full_buggy_ranges(buggy_lines, fixed_lines):
    diff = unified_diff(buggy_lines, fixed_lines, lineterm='')
    buggy_line_nums = set()
    for line in diff:
        if line.startswith('@@'):
            match = re.search(r'-(\d+),?(\d*)', line)
            if match:
                start_line = int(match.group(1))
                length = int(match.group(2)) if match.group(2) else 1
                for i in range(start_line, start_line + length):
                    buggy_line_nums.add(i)
    return buggy_line_nums

def analyze_files(buggy_path, fixed_path, output_csv):
    with open(buggy_path, 'r') as f1, open(fixed_path, 'r') as f2:
        buggy_lines = f1.readlines()
        fixed_lines = f2.readlines()
    buggy_block_lines = get_full_buggy_ranges(buggy_lines, fixed_lines)

    file_exists = os.path.exists(output_csv)
    write_header = not file_exists or os.path.getsize(output_csv) == 0

    with open(output_csv, 'a', newline='') as csvfile:
        example_features = extract_features("int x = 5;", 0)
        fieldnames = ['LineNumber'] + list(example_features.keys()) + ['Label']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        current_depth = 0
        for i, line in enumerate(buggy_lines):
            line_str = line.strip()
            features = extract_features(line_str, current_depth)
            features['LineNumber'] = i + 1
            features['Label'] = 1 if (i + 1) in buggy_block_lines else 0
            writer.writerow(features)
            open_braces = line.count('{')
            close_braces = line.count('}')
            current_depth += open_braces - close_braces

def merge_all_scores(features_path, ochiai_path, tarantula_path, jaccard_path, coverage_path, output_path, file_name, bug_id):
    def parse_score_file(path, score_col_name):
        scores = {}
        with open(path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f, delimiter=';')
            for row in reader:
                name = row['name']
                try:
                    line_num = int(name.split(':')[-1])
                    scores[line_num] = float(row[score_col_name])
                except Exception:
                    continue
        return scores

    def parse_coverage_file(path):
        coverage = {}
        with open(path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    line_num = int(row['name'].split(':')[-1])
                    coverage[line_num] = {
                        'ef': row['ef'], 'ep': row['ep'], 'nf': row['nf'], 'np': row['np']
                    }
                except Exception:
                    continue
        return coverage

    def sci_fmt(val):
        try:
            f = float(val)
            if abs(f) >= 10000 or (abs(f) > 0 and abs(f) < 0.0001):
                return "{:.3e}".format(f)
            else:
                return str(round(f, 6))
        except Exception:
            return val

    ochiai_scores = parse_score_file(ochiai_path, 'suspiciousness_value')
    tarantula_scores = parse_score_file(tarantula_path, 'suspiciousness_value')
    jaccard_scores = parse_score_file(jaccard_path, 'suspiciousness_value')
    coverage = parse_coverage_file(coverage_path)

    file_exists = os.path.exists(output_path)
    write_header = not file_exists or os.path.getsize(output_path) == 0

    with open(features_path, newline='', encoding='utf-8') as fin, \
         open(output_path, 'a', newline='', encoding='utf-8') as fout:

        reader = csv.DictReader(fin)
        base_fields = ['file_name', 'bug_id']
        fieldnames = base_fields + reader.fieldnames + ['ef', 'ep', 'nf', 'np', 'Ochiai', 'Tarantula', 'Jaccard']
        writer = csv.DictWriter(fout, fieldnames=fieldnames)

        if write_header:
            writer.writeheader()

        for row in reader:
            new_row = row.copy()
            line_num = int(new_row['LineNumber'])
            new_row['file_name'] = file_name
            new_row['bug_id'] = bug_id
            cov = coverage.get(line_num, None)
            new_row['ef'] = cov['ef'] if cov else 0
            new_row['ep'] = cov['ep'] if cov else 0
            new_row['nf'] = cov['nf'] if cov else 0
            new_row['np'] = cov['np'] if cov else 0
            new_row['Ochiai'] = sci_fmt(ochiai_scores.get(line_num, 0.0))
            new_row['Tarantula'] = sci_fmt(tarantula_scores.get(line_num, 0.0))
            new_row['Jaccard'] = sci_fmt(jaccard_scores.get(line_num, 0.0))
            writer.writerow(new_row)
def main():
    if len(sys.argv) != 11:
        print("Usage:")
        print("python your_script.py <buggy_file> <fixed_file> <matrix.txt> <spectra.csv> "
              "<ochiai.csv> <tarantula.csv> <jaccard.csv> <final_output.csv> <file_name> <bug_id>")
        sys.exit(1)

    (buggy_file, fixed_file, matrix_txt, spectra_csv, ochiai_csv,
     tarantula_csv, jaccard_csv, final_csv, file_name, bug_id) = sys.argv[1:11]

    static_csv = "static_features.csv"
    coverage_csv = "line_level_coverage.csv"

    print("Step 1: Extracting static features...")
    analyze_files(buggy_file, fixed_file, static_csv)

    print("Step 2: Computing coverage metrics (ef, ep, nf, np)...")
    compute_line_coverage(matrix_txt, spectra_csv, coverage_csv)

    print("Step 3: Merging all scores and writing final results...")
    merge_all_scores(static_csv, ochiai_csv, tarantula_csv, jaccard_csv, coverage_csv, final_csv, file_name, bug_id)

    print(f"✅ Completed: Appended bug {bug_id} data to {final_csv}")

# Required utility
def compute_line_coverage(matrix_path, spectra_path, output_csv):
    with open(spectra_path, newline='', encoding='utf-8') as f:
        next(f)
        line_ids = [line.strip() for line in f]

    matrix = []
    test_outcomes = []
    with open(matrix_path, newline='', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split()
            outcome = parts[-1]
            if outcome in ['+', '-']:
                coverage = [int(x) for x in parts[:-1]]
                test_outcomes.append('PASS' if outcome == '+' else 'FAIL')
                matrix.append(coverage)

    ef, ep, nf, np_ = [], [], [], []
    for col in range(len(line_ids)):
        ef_count = ep_count = nf_count = np_count = 0
        for row in range(len(test_outcomes)):
            covered = matrix[row][col]
            if test_outcomes[row] == 'FAIL':
                if covered: ef_count += 1
                else: nf_count += 1
            else:
                if covered: ep_count += 1
                else: np_count += 1
        ef.append(ef_count)
        ep.append(ep_count)
        nf.append(nf_count)
        np_.append(np_count)

    file_exists = os.path.exists(output_csv)
    write_header = not file_exists or os.path.getsize(output_csv) == 0

    with open(output_csv, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(['name', 'ef', 'ep', 'nf', 'np'])
        for i in range(len(line_ids)):
            writer.writerow([line_ids[i], ef[i], ep[i], nf[i], np_[i]])

if __name__ == '__main__':
    main()