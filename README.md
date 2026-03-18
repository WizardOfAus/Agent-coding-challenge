# AI Agent Take-Home Assignment

## Overview

You'll build a file-editing agent: a program that takes a natural language instruction and a file path, uses an LLM to figure out what to change, and writes the result back. The key constraint: **the LLM should drive the process, not your code.** Instead of hardcoding the steps (read → prompt → write), give the LLM tools it can call and let it decide how to accomplish the task.

---

## Problem 1: Build the Agent

Build a tool-use agent in the `agent/` directory. Your agent should:

- Take a natural language instruction and a file path as input
- Give the LLM access to tools (at minimum: reading files and writing files) and let it decide how to use them to accomplish the instruction
- Handle the tool-call loop: send the instruction to the LLM, execute whatever tools it calls, feed results back, and repeat until the LLM is done
- Handle at least one failure case gracefully (file not found, LLM error, bad tool call, etc.)

`agent/main.py` has an entry point and test invocations. `agent/tools.py` is available for your utilities. How you organize the code is up to you.

## Problem 2: Add a Safety Check

Before any write operation, the agent must perform a safety check of your choice. Examples: diff size limit, backup creation, user confirmation, content validation — pick whatever you think matters most for a tool that edits files on behalf of a user.

You must explain your choice in `SUBMISSION.md`.

## Problem 3: Add Observability

Add whatever logging, tracing, or output you think is necessary so that if a user reports "the agent did something weird," you could reconstruct exactly what happened in that single run — the tools that were called, in what order, with what arguments, what the LLM decided at each step, and the final outcome — without reproducing the bug.

There is no single right answer here. We want to see what you think is important to capture and what you deliberately leave out.

---

## Rules

- **AI tools are encouraged.** Claude Code, Cursor, Copilot, whatever you use day-to-day. This is not a memory test.
- **Use the provided API key.** We've included a temporary Anthropic key in the email. You're welcome to use a different LLM if you prefer.
- **Time budget: 2–3 hours.** Stop at 3 hours even if you're not finished. Tell us where you stopped in `SUBMISSION.md`.
- **We grade on judgment and taste, not feature completeness.** A well-reasoned partial solution beats a sloppy complete one.

---

## Quickstart

```bash
# Requires Python 3.10+
pip install -r requirements.txt
cp .env.example .env
# Fill in your API key in .env
python agent/main.py
```

---

## Test Instructions

Before submitting, verify your agent works on all three of these instructions:

1. **Typo fix:** Run against `test_files/sample.txt` with the instruction:
   > "Fix the typo 'recieve' wherever it appears and replace with 'receive'"

2. **Comment removal (straightforward):** Run against `test_files/large.py` with the instruction:
   > "Remove all the commented-out lines"

3. **Comment removal (tricky):** Run the same instruction against `test_files/tricky.py`:
   > "Remove all the commented-out lines"
   >
   > This file contains things that look like comments but are functional (linter directives, type hints, formatter controls). Your agent should handle this gracefully. What it does — and what it chooses *not* to do — is part of the assessment.

If any of these don't produce correct output, note what went wrong in `SUBMISSION.md`.
