
PLAYBOOK_REGISTRY = []


def register_playbook(name, diagnose, arguments):
    """
    Register a diagnosis playbook.

    Each playbook declares the context arguments it requires.
    """

    if not name or not callable(diagnose):
        raise ValueError("A valid name and diagnosis function are required.")

    if any(item["name"] == name for item in PLAYBOOK_REGISTRY):
        raise ValueError(f"Playbook already registered: {name}")

    PLAYBOOK_REGISTRY.append({
        "name": name,
        "diagnose": diagnose,
        "arguments": list(arguments)
    })


def get_registered_playbooks():
    """Return a copy of the registered playbook definitions."""
    return PLAYBOOK_REGISTRY.copy()


def run_registered_playbooks(context):
    """
    Execute registered playbooks in priority order.

    Return the first evidence-supported diagnosis.
    Skip playbooks whose required context is unavailable.
    """

    for playbook in PLAYBOOK_REGISTRY:

        required_arguments = playbook["arguments"]

        # Avoid KeyError when required context is unavailable.
        if not all(key in context for key in required_arguments):
            continue

        arguments = {
            key: context[key]
            for key in required_arguments
        }

        result = playbook["diagnose"](**arguments)

        if result is not None:
            return {
                "playbook": playbook["name"],
                "diagnosis": result
            }

    return None


# Import and register the available diagnosis playbooks.

from backend.playbooks.schema_playbook import diagnose_schema_failure
from backend.playbooks.api_rate_limit_playbook import (
    diagnose_api_rate_limit_failure
)
from backend.playbooks.extended_playbooks import (
    EXTENDED_PLAYBOOK_SPECS,
    make_class_diagnoser,
)
from backend.playbooks.pipeline_failure_playbook import (
    diagnose_pipeline_failure
)


register_playbook(
    name="schema_failure",
    diagnose=diagnose_schema_failure,
    arguments=[
        "evidence",
        "removed_columns",
        "hypotheses",
        "evidence_lookup",
        "refs_for",
        "has_supported_hypothesis"
    ]
)

register_playbook(
    name="api_rate_limit_failure",
    diagnose=diagnose_api_rate_limit_failure,
    arguments=[
        "evidence",
        "detection",
        "payload",
        "hypotheses",
        "refs_for",
        "has_supported_hypothesis"
    ]
)

for _failure_class in EXTENDED_PLAYBOOK_SPECS:
    register_playbook(
        name=_failure_class,
        diagnose=make_class_diagnoser(_failure_class),
        arguments=[
            "evidence",
            "detection",
            "refs_for",
        ],
    )

register_playbook(
    name="pipeline_failure",
    diagnose=diagnose_pipeline_failure,
    arguments=[
        "evidence",
        "detection",
        "payload",
        "refs_for"
    ]
)
