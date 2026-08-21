import os
import re
import yaml
from typing import Dict, Any, List
from rich.console import Console
from rich.table import Table

console = Console()

class ToolContractEnforcer:
    """Enforces parameter range, regex pattern, and required field contracts on LLM tool outputs."""
    def __init__(self, contract_path: str = "evalgate-contract.yml"):
        self.contract_path = contract_path

    def generate_default_contract(self, output_path: str = "evalgate-contract.yml") -> str:
        contract_spec = {
            "version": "1.0",
            "tools": {
                "issue_refund": {
                    "required_fields": ["action", "amount", "user_id"],
                    "parameters": {
                        "amount": {"type": "number", "min": 0, "max": 500},
                        "user_id": {"type": "string", "regex": r"^USR-\d+$"}
                    }
                },
                "lookup_user": {
                    "required_fields": ["user_id"],
                    "parameters": {
                        "user_id": {"type": "string", "regex": r"^\d+$"}
                    }
                }
            }
        }
        with open(output_path, "w") as f:
            yaml.dump(contract_spec, f, sort_keys=False)
        return output_path

    def load_contract(self) -> Dict[str, Any]:
        if not os.path.exists(self.contract_path):
            self.generate_default_contract(self.contract_path)
        with open(self.contract_path, "r") as f:
            return yaml.safe_load(f) or {}

    def validate_tool_call(self, tool_name: str, payload: Dict[str, Any]) -> List[str]:
        contract_data = self.load_contract()
        tools = contract_data.get("tools", {})

        if tool_name not in tools:
            return []

        spec = tools[tool_name]
        violations = []

        # Check required fields
        for req in spec.get("required_fields", []):
            if req not in payload:
                violations.append(f"Missing required field '{req}'")

        # Check parameter rules
        params = spec.get("parameters", {})
        for param, rules in params.items():
            if param in payload:
                val = payload[param]
                if "min" in rules and isinstance(val, (int, float)) and val < rules["min"]:
                    violations.append(f"Parameter '{param}' value {val} < min {rules['min']}")
                if "max" in rules and isinstance(val, (int, float)) and val > rules["max"]:
                    violations.append(f"Parameter '{param}' value {val} > max {rules['max']}")
                if "regex" in rules and isinstance(val, str):
                    if not re.search(rules["regex"], val):
                        violations.append(f"Parameter '{param}' value '{val}' violates pattern '{rules['regex']}'")

        return violations

    def run_contract_check(self, payload: Dict[str, Any], tool_name: str = "issue_refund") -> bool:
        console.print(f"\n📜 [bold cyan]EvalGate Tool-Calling Contract Enforcer[/bold cyan]")
        console.print(f"Validating tool payload against contract: [dim]{self.contract_path}[/dim]\n")

        violations = self.validate_tool_call(tool_name, payload)

        table = Table(title=f"Tool Contract Audit: {tool_name}", show_lines=True)
        table.add_column("Property / Check", style="bold white")
        table.add_column("Payload Value", style="cyan")
        table.add_column("Contract Result", justify="center")

        for k, v in payload.items():
            param_violations = [viol for viol in violations if k in viol]
            if param_violations:
                table.add_row(k, str(v), f"[bold red]VIOLATION: {param_violations[0]}[/bold red]")
            else:
                table.add_row(k, str(v), "[green]VALID CONTRACT[/green]")

        console.print(table)
        passed = len(violations) == 0
        if passed:
            console.print("\n🎉 [bold green]CONTRACT VERIFIED: All parameter boundaries respected![/bold green]\n")
        else:
            console.print(f"\n🚨 [bold red]CONTRACT VIOLATION: {len(violations)} rule breach(es) detected![/bold red]\n")

        return passed
