# Personal Assistant Agent

A small personal assistant that answers questions by calling tools. It can tell you the
weather, list your upcoming trips and add reminders. It is a learning project: one file,
no agent framework.

## What it does

`agent.py` sends your question to Claude (`claude-haiku-5-5`). Claude decides which tools
to call, the program runs them, and Claude writes the answer.

The tools are:

- **`get_weather(city)`**: live weather for a city, now and for the next 7 days.
  The weather comes from [Open-Meteo](https://open-meteo.com/), a free service that needs no key.
- **`get_my_trips()`**: your upcoming trips. These come from a pretend calendar in `toolbox.py`.
- **`add_reminder(text, date)`**: saves a reminder for a day from today up to 30 days ahead.
  Reminders are pretend too: they are kept in memory and start fresh each time you run the program.

`toolbox.py` holds the three functions. `agent.py` calls them. Do not edit `toolbox.py`.

There are two ways to run the agent loop:

- `ask()` runs the loop by hand on the Messages API.
- `ask_with_runner()` uses the SDK's Tool Runner, which runs the same loop for us.

The loop stops after `MAX_STEPS` (8) model calls. If a tool fails, the error is sent back to
the model, which explains it in plain words.

## Install

You need Python 3.10 or newer.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Create a file called `.env` in this folder with your API key. Do not share it or commit it:

```
ANTHROPIC_API_KEY=your-key-here
```

## Run

Run these from this folder:

```
.venv/bin/python agent.py "What is the weather in Atlanta, and when do I leave for Chicago?"
```

Run the built-in test questions, one after another:

```
.venv/bin/python agent.py --test
```

Use the Tool Runner instead of the hand-written loop. Add this flag to any command above:

```
.venv/bin/python agent.py --runner "Do I need an umbrella on my next trip?"
```

Check the three tools work without calling the model:

```
.venv/bin/python agent.py --try-tools
```

## What I saw

<!-- Fill this in as you test: what worked, what surprised you, what went wrong. -->
