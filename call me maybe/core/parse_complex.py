"""Extraction for SQL, file, template, and regex functions."""

import re

from core.text import coerce_value, extract_quoted


def extract_sql_or_file(name: str, params: dict[str, dict], prompt: str) -> dict[str, object] | None:
    """Extract args for SQL and file functions.

    Args:
        name: Function name.
        params: Parameter schema map.
        prompt: User prompt.

    Returns:
        Argument dict or None when not handled.
    """
    keys = list(params.keys())
    quoted = extract_quoted(prompt)
    if name == "fn_execute_sql_query":
        k_query = keys[0] if len(keys) > 0 else "query"
        k_db = keys[1] if len(keys) > 1 else "database"
        query = quoted[0] if quoted else ""
        for cand in quoted:
            if re.search(r"(?i)\b(select|insert|update|delete)\b", cand):
                query = cand
                break
        db_match = re.findall(r"(?i)(\w[\w\-]*)\s+database", prompt)
        db = db_match[-1] if db_match else "production"
        return {k_query: coerce_value(query, params.get(k_query, {}).get("type", "string")),
                k_db: coerce_value(db, params.get(k_db, {}).get("type", "string"))}
    if name == "fn_read_file":
        k_path = keys[0] if len(keys) > 0 else "path"
        k_enc = keys[1] if len(keys) > 1 else "encoding"
        path = ""
        win = re.search(r"([A-Za-z]:\\[^\s'\"`]+)", prompt)
        unix = re.search(r"(/[^\s'\"`]+)", prompt)
        if win:
            path = win.group(1).rstrip(".,;:")
        elif unix:
            path = unix.group(1).rstrip(".,;:")
        elif quoted:
            path = quoted[0]
        enc_match = re.search(r"(?i)\b(utf-8|utf8|latin-1|latin1|ascii|utf-16|utf16)\b", prompt)
        enc = (enc_match.group(1).lower().replace("utf8", "utf-8").replace("latin1", "latin-1")
               if enc_match else "utf-8")
        return {k_path: coerce_value(path, params.get(k_path, {}).get("type", "string")),
                k_enc: coerce_value(enc, params.get(k_enc, {}).get("type", "string"))}
    return None


def extract_template_or_regex(name: str, params: dict[str, dict], prompt: str) -> dict[str, object] | None:
    """Extract args for template and regex-substitution functions.

    Args:
        name: Function name.
        params: Parameter schema map.
        prompt: User prompt.

    Returns:
        Argument dict or None when not handled.
    """
    keys = list(params.keys())
    quoted = extract_quoted(prompt)
    if name == "fn_format_template":
        key = keys[0] if keys else "template"
        match = re.search(r"(?i)format\s+template\s*:\s*(.*)$", prompt, re.DOTALL)
        value = match.group(1).strip() if match else prompt
        return {key: coerce_value(value, params.get(key, {}).get("type", "string"))}
    if name == "fn_substitute_string_with_regex":
        k_src = keys[0] if len(keys) > 0 else "source_string"
        k_rgx = keys[1] if len(keys) > 1 else "regex"
        k_rep = keys[2] if len(keys) > 2 else "replacement"
        low = prompt.lower()
        doubles = re.findall(r'"([^"]+)"', prompt)
        singles = re.findall(r"'([^']+)'", prompt)
        source = max(doubles, key=len) if doubles else (max(singles, key=len) if singles else prompt)
        rep_match = re.search(r"(?i)\bwith\s+[\"']([^\"']+)[\"']\s+\bin\b", prompt)
        rep = rep_match.group(1).strip() if rep_match else ""
        if not rep:
            end = re.search(r"(?i)\bwith\s+[\"']?([^\"']+?)[\"']?\s*$", prompt.strip())
            rep = end.group(1).strip().strip("'\"") if end else ""
        if "asterisk" in rep.lower() or rep == "*":
            rep = "*"
        if "number" in low or "digit" in low:
            regex = r"\d+"
        elif "vowel" in low:
            regex = "[aeiouAEIOU]"
        else:
            word = re.search(r"(?i)\bword\s+['\"]([^'\"]+)['\"]", prompt)
            regex = r"\b" + re.escape(word.group(1)) + r"\b" if word else (r"\b" + re.escape(min(singles, key=len)) + r"\b" if singles else ".*")
        return {k_src: coerce_value(source, params.get(k_src, {}).get("type", "string")),
                k_rgx: coerce_value(regex, params.get(k_rgx, {}).get("type", "string")),
                k_rep: coerce_value(rep, params.get(k_rep, {}).get("type", "string"))}
    return None
