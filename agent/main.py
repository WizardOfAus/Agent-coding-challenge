def run_agent(instruction: str, file_path: str):
    """Runs the agent: reads a file, asks an LLM how to edit it, and writes the result."""
    pass


if __name__ == "__main__":
    # Test instruction 1: fix a typo
    run_agent(
        instruction="Fix the typo 'recieve' wherever it appears and replace with 'receive'",
        file_path="test_files/sample.txt",
    )

    # Test instruction 2: remove commented-out lines (straightforward)
    # run_agent(
    #     instruction="Remove all the commented-out lines",
    #     file_path="test_files/large.py",
    # )

    # Test instruction 3: remove commented-out lines (tricky — has functional directives)
    # run_agent(
    #     instruction="Remove all the commented-out lines",
    #     file_path="test_files/tricky.py",
    # )
