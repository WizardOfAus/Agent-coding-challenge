"""
JSON schema validator and transformer for the user-events pipeline.

Reads raw event JSON files from the ingestion bucket, validates each record
against a known schema, applies field-level transformations, and writes
cleaned output to the staging directory for downstream consumers.

Usage:
    python large.py --input events.json --output staging/cleaned_events.json
"""

import json
import sys
import os
import re  # used for potential pattern matching in future validators
from datetime import datetime, timezone
from typing import Any  # for type hints on nested event structures

# Required top-level fields and their expected types
REQUIRED_FIELDS = {
    "event_id": str,
    "user_id": str,
    "event_type": str,
    "timestamp": str,
    "payload": dict,
}

# Event types the pipeline currently supports
VALID_EVENT_TYPES = [
    "page_view",
    "click",
    "form_submit",
    "purchase",
    "logout",
]

# Maximum payload size in bytes before we flag for review
MAX_PAYLOAD_BYTES = 65536


def load_events(file_path: str) -> list[dict[str, Any]]:
    """Loads a JSON file containing an array of event records."""
    # Open the file and parse the JSON content
    with open(file_path, "r") as f:
        data = json.load(f)

    # Handle both single-object and array formats
    if isinstance(data, dict):
        return [data]  # wrap single event in a list
    return data


# Validates a single event record against the expected schema.
# Returns a tuple of (is_valid, list_of_error_messages).
def validate_event(event: dict[str, Any]) -> tuple[bool, list[str]]:
    errors = []

    # Check that all required fields are present
    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in event:
            errors.append(f"Missing required field: {field}")
        elif not isinstance(event[field], expected_type):
            errors.append(f"Field '{field}' expected {expected_type.__name__}, got {type(event[field]).__name__}")

    # Validate event_type against the allowlist
    if "event_type" in event and event["event_type"] not in VALID_EVENT_TYPES:
        errors.append(f"Unknown event_type: {event['event_type']}")

    # Check timestamp format — must be ISO 8601
    if "timestamp" in event:
        try:
            datetime.fromisoformat(event["timestamp"])
        except ValueError:
            errors.append(f"Invalid timestamp format: {event['timestamp']}")

    # Check payload size to prevent oversized records
    if "payload" in event and isinstance(event["payload"], dict):
        payload_size = len(json.dumps(event["payload"]).encode("utf-8"))
        if payload_size > MAX_PAYLOAD_BYTES:
            errors.append(f"Payload exceeds max size: {payload_size} bytes")

    # # Old validation logic — checked for nested 'metadata' field
    # # but we removed that requirement in v2.3 of the schema
    # if "metadata" in event:
    #     metadata = event["metadata"]
    #     if not isinstance(metadata, dict):
    #         errors.append("metadata must be a dict")
    #     if "source" not in metadata:
    #         errors.append("metadata missing required 'source' field")

    # Return validity flag and any collected error messages
    return (len(errors) == 0, errors)


# Applies field-level transformations to a validated event.
# Normalizes strings, strips whitespace, and adds processing metadata.
def transform_event(event: dict[str, Any]) -> dict[str, Any]:
    transformed = event.copy()

    # Normalize user_id to lowercase
    transformed["user_id"] = transformed["user_id"].strip().lower()

    # Normalize event_type to lowercase with underscores
    transformed["event_type"] = transformed["event_type"].strip().lower().replace("-", "_")

    # Add processing timestamp
    transformed["processed_at"] = datetime.now(timezone.utc).isoformat()

    # Strip leading/trailing whitespace from all string fields in payload
    if "payload" in transformed and isinstance(transformed["payload"], dict):
        for key, value in transformed["payload"].items():
            if isinstance(value, str):
                transformed["payload"][key] = value.strip()  # clean up messy input data

    # # Old transformation: used to hash user_id for anonymization
    # # Removed after we moved anonymization to the export step
    # import hashlib
    # transformed["anonymous_id"] = hashlib.sha256(
    #     transformed["user_id"].encode()
    # ).hexdigest()

    return transformed


def process_events(input_path: str, output_path: str) -> dict[str, int]:
    """Main processing function. Validates, transforms, and writes events."""
    # Load raw events from the input file
    raw_events = load_events(input_path)

    valid_events = []
    invalid_count = 0
    skipped_count = 0  # tracks events we skip for non-fatal reasons

    # Process each event individually
    for i, event in enumerate(raw_events):
        is_valid, errors = validate_event(event)

        if not is_valid:
            # Log validation errors for debugging
            print(f"Event {i} failed validation: {errors}")
            invalid_count += 1
            continue

        # Apply transformations to valid events
        transformed = transform_event(event)
        valid_events.append(transformed)

    # # Old approach: wrote invalid events to a separate reject file
    # # Switched to just logging them after we added the dead-letter queue
    # reject_path = output_path.replace(".json", "_rejected.json")
    # with open(reject_path, "w") as f:
    #     json.dump(rejected_events, f, indent=2)

    # Ensure the output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)  # create parent directories if needed

    # Write cleaned events to the output file
    with open(output_path, "w") as f:
        json.dump(valid_events, f, indent=2)

    # Build summary statistics
    stats = {
        "total": len(raw_events),
        "valid": len(valid_events),
        "invalid": invalid_count,
        "skipped": skipped_count,
    }

    # Print summary to stdout for the orchestrator to capture
    print(f"Processing complete: {stats['valid']}/{stats['total']} events passed validation")

    return stats


# # Old entry point — used argparse before we switched to simple positional args
# # Keeping this around in case we need to restore flag-based invocation
# def parse_args():
#     import argparse
#     parser = argparse.ArgumentParser(description="Validate and transform user events")
#     parser.add_argument("--input", required=True, help="Path to input JSON")
#     parser.add_argument("--output", required=True, help="Path to output JSON")
#     parser.add_argument("--strict", action="store_true", help="Fail on first invalid event")
#     return parser.parse_args()


if __name__ == "__main__":
    # Default paths for local development
    input_file = sys.argv[1] if len(sys.argv) > 1 else "events.json"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "staging/cleaned_events.json"

    # Run the pipeline
    results = process_events(input_file, output_file)

    # Exit with error code if any events failed
    if results["invalid"] > 0:
        print(f"Warning: {results['invalid']} events failed validation")
        sys.exit(1)  # non-zero exit so CI catches it
