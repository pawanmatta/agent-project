# Personal Assistant Agent — Project Plan

This is a small personal assistant agent built step by step as a learning project.
The user is a beginner. Keep everything simple, readable and well commented.

## Goal

`agent.py` is an assistant. It answers a question by calling tools:

- `get_weather` — live weather
- `get_my_trips` — the user's upcoming trips
- `add_reminder` — add a reminder

## Files

- `agent.py` — the only file we write. Built step by step (see Build Steps below).
- `toolbox.py` — given by the user. **Never edit it.** `agent.py` imports it and calls
  `toolbox.get_weather`, `toolbox.get_my_trips` and `toolbox.add_reminder`.
- `.env` — contains `ANTHROPIC_API_KEY`. See Secrets below.
- `.venv/` — the project virtual environment in this folder.
- `CLAUDE.md` — this plan. Reread it at the start of each session.

Do not change any other file than the one needed for the current step.

## Environment

- Python 3.10 or newer.
- Run everything from this folder (the project root).
- Use the virtual environment in `.venv`, e.g. `.venv/bin/python agent.py ...`.
- Libraries are already installed in `.venv`: `anthropic` and `python-dotenv`.
- Model: `claude-haiku-5-5`.

## Secrets

- The API key is `ANTHROPIC_API_KEY`, stored in `.env`.
- Load it with `python-dotenv` (`load_dotenv()`), then the Anthropic client reads it from the environment.
- Never print the key, never show it to the user, and never write it into code.

## Code Rules

- One file: `agent.py`.
- No classes. No agent frameworks (no LangChain, no similar libraries).
- Keep the code simple and well commented for a beginner.
- Sections of `agent.py`, in this order:
  1. `SYSTEM` — the system prompt (a string).
  2. `TOOLS` — tool definitions as plain Python dicts (name, description, input_schema).
  3. `run_tool(name, tool_input)` — calls the matching `toolbox` function and returns its result.
  4. `ask(question)` — the agent loop written by hand on the Messages API:
     send message, if the reply asks for a tool then run it and send the result back, repeat until done.
  5. `ask_with_runner(question)` — the same job using the SDK's Tool Runner
     (`client.beta.messages.tool_runner`).
  6. `main()` — uses `argparse` to read the question from the command line and print the answer.

## Build Steps

Build only the step the user asks for. Do not build ahead.

After each change, tell the user the exact command to test it, using the `.venv` python, e.g.:

```
.venv/bin/python agent.py "What is the weather in London?"
```

## Working Agreements

- Do not write Python until the user asks for a specific step.
- After each change, give the exact test command.
- Do not change files other than `agent.py` and `CLAUDE.md` unless the user asks.
- Never edit `toolbox.py`.

## Status

- Planning done. No Python written yet.
