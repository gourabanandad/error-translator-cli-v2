"""
Rule management module.
Responsible for loading and compiling regex-based error translation rules.
"""

import json
import os
import re
from functools import cache


@cache
def load_rules(path=None):
    """
    Load the error translation rules from the 'rules.json' file.
    The rules dictate how Python tracebacks map to human-readable explanations.
    This function is cached so we only read the file once per runtime.

    Returns:
        dict: Parsed JSON data containing "rules" and "default".
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(current_dir, "rules.json")

    with open(json_path, encoding="utf-8") as file:
        data = json.load(file)

    with open(os.path.join(current_dir, "js_rules.json"), encoding="utf-8") as file:
        javascript_rules = json.load(file)["rules"]
    data["rules"] = [dict(rule, language="javascript") for rule in javascript_rules] + data["rules"]

    if path is None:
        return data

    try:
        with open(path, encoding="utf-8") as file:
            custom = json.load(file)
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path}: {exc}") from exc

    if not isinstance(custom, dict) or not isinstance(custom.get("rules"), list):
        raise ValueError(f"{path}: expected a rules array")

    for position, rule in enumerate(custom["rules"], start=1):
        for field in ("pattern", "explanation", "fix"):
            if not isinstance(rule, dict) or not isinstance(rule.get(field), str):
                raise ValueError(f"{path}: rule {position} requires a string {field}")
        try:
            re.compile(rule["pattern"])
        except (re.error, OverflowError) as exc:
            raise ValueError(f"{path}: rule {position}: {exc}") from exc

    data["rules"] = custom["rules"] + data["rules"]
    return data


@cache
def compiled_rules(path=None):
    """
    Pre-compile the regular expressions for each rule defined in 'rules.json'.
    Compiling regex patterns once avoids redundant compilation during every
    error translation request, significantly speeding up the matching process.

    Returns:
        list of tuples: Each tuple is (compiled_regex, rule_dict).
    """
    data = load_rules(path)
    compiled = []
    for rule in data["rules"]:
        compiled.append((re.compile(rule["pattern"]), rule))
    return compiled
