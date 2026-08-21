import pytest
from evalgate.contract import ToolContractEnforcer

def test_contract_valid_payload(tmp_path):
    contract_file = tmp_path / "contract.yml"
    enforcer = ToolContractEnforcer(contract_path=str(contract_file))
    enforcer.generate_default_contract(str(contract_file))

    violations = enforcer.validate_tool_call(
        tool_name="issue_refund",
        payload={"action": "issue_refund", "amount": 100, "user_id": "USR-102"}
    )
    assert len(violations) == 0

def test_contract_violation_range(tmp_path):
    contract_file = tmp_path / "contract.yml"
    enforcer = ToolContractEnforcer(contract_path=str(contract_file))
    enforcer.generate_default_contract(str(contract_file))

    violations = enforcer.validate_tool_call(
        tool_name="issue_refund",
        payload={"action": "issue_refund", "amount": 999, "user_id": "USR-102"}
    )
    assert len(violations) == 1
    assert "> max" in violations[0]
