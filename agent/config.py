def get_mock_llm_response(instruction: str, file_content: str) -> str:
    """Fallback mock for testing the pipeline without an API key.

    Only use this if you can't connect to a real LLM. The mock handles
    one simple case (the typo fix) but won't help with the harder test
    cases — you'll need a real LLM for those.

    Args:
        instruction: The natural language instruction.
        file_content: The current file content.

    Returns:
        The modified file content.
    """
    if "recieve" in instruction.lower() or "recieve" in file_content:
        return file_content.replace("recieve", "receive")

    return file_content
