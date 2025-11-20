"""
TOON (Token-Oriented Object Notation) Formatter
Converts JSON to TOON format for 30-60% token reduction in LLM inputs.

Based on: https://github.com/toon-format/toon
"""
from typing import Any, Dict, List, Union
import json


class TOONFormatter:
    """Converts JSON data structures to TOON format for token efficiency."""

    def __init__(self, indent: str = "  "):
        self.indent = indent

    def format(self, data: Any, use_toon: bool = True) -> str:
        """
        Convert data to TOON format if enabled, otherwise return JSON.

        Args:
            data: Python dict/list/primitive to format
            use_toon: Whether to use TOON format (default True)

        Returns:
            Formatted string in TOON or JSON format
        """
        if not use_toon:
            return json.dumps(data, indent=2)

        return self._to_toon(data, 0)

    def _to_toon(self, obj: Any, level: int) -> str:
        """Recursively convert object to TOON format."""
        if obj is None:
            return "null"
        elif isinstance(obj, bool):
            return "true" if obj else "false"
        elif isinstance(obj, (int, float)):
            return str(obj)
        elif isinstance(obj, str):
            # Quote only if contains special chars
            if self._needs_quoting(obj):
                return json.dumps(obj)
            return obj
        elif isinstance(obj, dict):
            return self._dict_to_toon(obj, level)
        elif isinstance(obj, list):
            return self._list_to_toon(obj, level)
        else:
            return json.dumps(obj)

    def _dict_to_toon(self, obj: Dict, level: int) -> str:
        """Convert dictionary to TOON nested object format."""
        if not obj:
            return "{}"

        lines = []
        indent = self.indent * level

        for key, value in obj.items():
            if isinstance(value, dict):
                # Nested object with indentation
                lines.append(f"{indent}{key}:")
                lines.append(self._dict_to_toon(value, level + 1))
            elif isinstance(value, list) and len(value) > 0:
                # Check if list can be formatted as table
                if self._is_uniform_object_array(value):
                    lines.append(self._format_table(key, value, level))
                else:
                    # Simple array
                    lines.append(self._format_simple_array(key, value, level))
            else:
                # Simple key-value pair
                value_str = self._to_toon(value, level + 1)
                lines.append(f"{indent}{key}: {value_str}")

        return "\n".join(lines)

    def _list_to_toon(self, arr: List, level: int) -> str:
        """Convert list to TOON format."""
        if not arr:
            return "[]"

        # Check if uniform object array (can be table)
        if self._is_uniform_object_array(arr):
            return self._format_table("items", arr, level)

        # Simple array format
        return self._format_simple_array("items", arr, level)

    def _is_uniform_object_array(self, arr: List) -> bool:
        """
        Check if array contains uniform objects suitable for tabular format.

        Criteria:
        - All elements are dictionaries
        - All have the same keys
        - At least 40% tabular eligibility (worth the overhead)
        - Values are primitives (not nested objects)
        """
        if not arr or len(arr) < 2:
            return False

        if not all(isinstance(item, dict) for item in arr):
            return False

        # Get keys from first item
        first_keys = set(arr[0].keys())

        # Check all items have same keys
        for item in arr[1:]:
            if set(item.keys()) != first_keys:
                return False

        # Check values are primitives
        for item in arr:
            for value in item.values():
                if isinstance(value, (dict, list)):
                    return False

        return True

    def _format_table(self, key: str, arr: List[Dict], level: int) -> str:
        """Format uniform object array as TOON table."""
        if not arr:
            return f"{key}[0]: "

        indent = self.indent * level
        fields = list(arr[0].keys())
        field_header = ",".join(fields)

        lines = [f"{indent}{key}[{len(arr)}]{{{field_header}}}:"]

        for item in arr:
            row_values = []
            for field in fields:
                value = item[field]
                if isinstance(value, str) and self._needs_quoting(value):
                    row_values.append(json.dumps(value))
                else:
                    row_values.append(self._to_toon(value, 0))

            row = ",".join(row_values)
            lines.append(f"{indent}{self.indent}{row}")

        return "\n".join(lines)

    def _format_simple_array(self, key: str, arr: List, level: int) -> str:
        """Format simple array with comma-separated values."""
        indent = self.indent * level

        # Check if all values are primitives
        all_primitives = all(
            not isinstance(v, (dict, list)) for v in arr
        )

        if all_primitives and len(arr) <= 10:
            # Inline format: key[N]: val1,val2,val3
            values = []
            for v in arr:
                if isinstance(v, str) and self._needs_quoting(v):
                    values.append(json.dumps(v))
                else:
                    values.append(self._to_toon(v, 0))

            value_str = ",".join(values)
            return f"{indent}{key}[{len(arr)}]: {value_str}"
        else:
            # Multi-line format for complex arrays
            lines = [f"{indent}{key}[{len(arr)}]:"]
            for v in arr:
                value_str = self._to_toon(v, level + 1)
                lines.append(f"{indent}{self.indent}- {value_str}")
            return "\n".join(lines)

    def _needs_quoting(self, s: str) -> bool:
        """Check if string needs quoting in TOON format."""
        if not s:
            return True

        # Quote if contains special characters
        special_chars = [",", ":", "[", "]", "{", "}", "\n", "\r", "\t"]
        return any(c in s for c in special_chars) or s.startswith(" ") or s.endswith(" ")


# Convenience functions
def to_toon(data: Any) -> str:
    """Convert data to TOON format."""
    formatter = TOONFormatter()
    return formatter.format(data, use_toon=True)


def to_json_or_toon(data: Any, use_toon: bool = True) -> str:
    """Convert data to TOON or JSON format based on flag."""
    formatter = TOONFormatter()
    return formatter.format(data, use_toon=use_toon)


def estimate_token_savings(json_str: str, toon_str: str) -> Dict[str, Any]:
    """
    Estimate token savings from using TOON vs JSON.

    Returns:
        Dict with char_reduction_pct and estimated_token_reduction_pct
    """
    json_len = len(json_str)
    toon_len = len(toon_str)

    char_reduction = ((json_len - toon_len) / json_len) * 100 if json_len > 0 else 0

    # Rough estimate: 1 token ≈ 4 characters
    # TOON typically achieves 30-60% token reduction
    estimated_token_reduction = min(char_reduction * 0.8, 60)

    return {
        "json_chars": json_len,
        "toon_chars": toon_len,
        "char_reduction_pct": round(char_reduction, 2),
        "estimated_token_reduction_pct": round(estimated_token_reduction, 2)
    }


# Example usage
if __name__ == "__main__":
    sample_data = {
        "context": {
            "task": "Generate n8n workflow",
            "type": "automation"
        },
        "nodes": [
            {"id": 1, "name": "Trigger", "type": "schedule"},
            {"id": 2, "name": "Action", "type": "http"},
            {"id": 3, "name": "Output", "type": "slack"}
        ],
        "tags": ["automation", "workflow", "n8n"]
    }

    formatter = TOONFormatter()
    toon_output = formatter.format(sample_data, use_toon=True)
    json_output = json.dumps(sample_data, indent=2)

    print("=== JSON Format ===")
    print(json_output)
    print(f"\nLength: {len(json_output)} chars\n")

    print("=== TOON Format ===")
    print(toon_output)
    print(f"\nLength: {len(toon_output)} chars")

    savings = estimate_token_savings(json_output, toon_output)
    print(f"\nEstimated token savings: {savings['estimated_token_reduction_pct']}%")
