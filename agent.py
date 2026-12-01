"""A small personal assistant that answers questions by calling tools.

Step 2: the tools. This file has the system prompt, the tool definitions and
run_tool(). There are no model calls yet.
"""

# --- Imports -----------------------------------------------------------------
import argparse              # reads options from the command line, like --try-tools
import datetime              # gives us today's date
import json                  # turns Python dicts into JSON text
from anthropic import Anthropic, beta_tool   # beta_tool turns a function into a tool
from anthropic.lib.tools import ToolError    # the error type the Tool Runner understands
from dotenv import load_dotenv
import toolbox               # the given file with get_weather, get_my_trips, add_reminder

# Read .env so ANTHROPIC_API_KEY is available. Never print the key.
load_dotenv()

# The Anthropic client. It reads ANTHROPIC_API_KEY from the environment.
client = Anthropic()

MODEL = "claude-haiku-5-5"

# The most model calls one question may take. This stops a loop that never ends.
MAX_STEPS = 8

# --- SYSTEM ------------------------------------------------------------------
# The system prompt tells the model who it is and how to behave.
# It is an f-string so it can include today's date. The model does not know
# what day it is, so we tell it.
SYSTEM = f"""You are a friendly personal assistant. You help with three things:
weather, my trips and reminders. Today's date is {datetime.date.today().isoformat()}.

Rules:
- Use the tools to get weather, trips and reminders. Never guess the weather,
  a trip or a date.
- If I mention a trip but do not say where or when, call get_my_trips first.
- Only add a reminder when I ask for one. If the day is not clear, ask me first.
- If a question has nothing to do with weather, trips or reminders, say politely
  that you can only help with those.
- Keep answers short and friendly.
- If a tool returns an error, explain it in plain words. Do not call the same tool
  again with the same input.
- Never state a weather report, a trip or a reminder that a tool did not actually return.
"""

# --- TOOLS -------------------------------------------------------------------
# Each tool is a plain dict. The model reads the name, description and
# input_schema to decide when and how to call the tool.
TOOLS = [
    {
        "name": "get_weather",
        "description": (
            "Get live weather for a city: right now, and for each of the next 7 days. "
            "Returns the temperature, the sky and the chance of rain. "
            "Use this whenever I ask about the weather. "
            "The city is a name only, like Atlanta or Hyderabad."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "The city name only, like Atlanta or Hyderabad.",
                },
            },
            "required": ["city"],
        },
    },
    {
        "name": "get_my_trips",
        "description": (
            "Get my upcoming trips: the city, the leave and return dates, and the reason. "
            "Call this first when I mention a trip without saying the city or the dates."
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "add_reminder",
        "description": (
            "Add a reminder to my list. This changes my reminders, so only use it when I "
            "asked for one. The date must be YYYY-MM-DD, from today up to 30 days ahead. "
            "It fails for a date in the past."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "What the reminder is about.",
                },
                "date": {
                    "type": "string",
                    "description": "The day for the reminder, in YYYY-MM-DD format.",
                },
            },
            "required": ["text", "date"],
        },
    },
]


# --- TEST_QUESTIONS -----------------------------------------------------------
# Questions used by "python agent.py --test" to check the agent's behaviour.
TEST_QUESTIONS = [
    "Is it warmer in Chicago or Hyderabad right now?",
    "Do I need an umbrella on my next trip?",
    "Remind me to pack a warm coat the day before my Chicago trip.",
    "Remind me to renew my passport on 1 January 2020.",
    "Can you book me a flight to Chicago?",
]


# --- run_tool ----------------------------------------------------------------
def run_tool(name, tool_input):
    """Call the toolbox function that matches the tool name.

    tool_input is a dict like {"city": "Atlanta"}. The ** operator passes its
    keys as named arguments, so {"city": "Atlanta"} becomes city="Atlanta".
    Returns the result as a JSON string.
    """
    if name == "get_weather":
        result = toolbox.get_weather(**tool_input)
    elif name == "get_my_trips":
        result = toolbox.get_my_trips(**tool_input)
    elif name == "add_reminder":
        result = toolbox.add_reminder(**tool_input)
    else:
        raise ValueError(f"Unknown tool: {name}")
    return json.dumps(result)


# --- ask ---------------------------------------------------------------------
def ask(question):
    """Answer a question. The model may call tools, and we loop until it is done.

    Each round: send the conversation to the model. If it wants a tool, run the
    tool, add the result to the conversation and go round again. If it does not
    want a tool, it has written its final answer, so return that text.
    """
    # The conversation so far. It starts with the user's question.
    messages = [{"role": "user", "content": question}]

    # Each pass through this loop is one call to the model. Stop after MAX_STEPS.
    for step in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=8000,
            system=SYSTEM,
            tools=TOOLS,
            messages=messages,
        )

        # Save the model's whole reply, so the next round remembers it.
        messages.append({"role": "assistant", "content": response.content})

        # Done: the model did not ask for a tool. Return its text.
        if response.stop_reason != "tool_use":
            texts = [block.text for block in response.content if block.type == "text"]
            return "\n".join(texts)

        # The model asked for one or more tools. Run each one and collect the results.
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
                # If the tool fails, send the error back to the model instead of crashing.
                try:
                    result = run_tool(block.name, block.input)
                    is_error = False
                except (LookupError, ValueError, ConnectionError) as e:
                    result = f"Error: {e}"
                    is_error = True
                print(f"  <- {result}")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,     # links the result to the request
                    "content": result,
                    "is_error": is_error,
                })

        # Send all the results back in one user message, then go round again.
        messages.append({"role": "user", "content": tool_results})

    # The loop ran out of steps without a final answer.
    return (f"Sorry, I couldn't finish that within {MAX_STEPS} steps. "
            "Could you ask it a different way?")


# --- Tools for the Tool Runner -----------------------------------------------
# The Tool Runner needs functions, not dicts. @beta_tool reads the function's
# name, type hints and docstring and builds the tool definition for us.
# Each function calls the matching function in toolbox.py and returns JSON text.

@beta_tool
def get_weather(city: str) -> str:
    """Get live weather for a city: right now, and for each of the next 7 days.

    Returns the temperature, the sky and the chance of rain.
    Use this whenever I ask about the weather. The city is a name only, like Atlanta or Hyderabad.

    Args:
        city: The city name only, like Atlanta or Hyderabad.
    """
    try:
        return json.dumps(toolbox.get_weather(city))
    except (LookupError, ValueError, ConnectionError) as e:
        raise ToolError(str(e))   # the runner sends this message back to the model


@beta_tool
def get_my_trips() -> str:
    """Get my upcoming trips: the city, the leave and return dates, and the reason.

    Call this first when I mention a trip without saying the city or the dates.
    """
    try:
        return json.dumps(toolbox.get_my_trips())
    except (LookupError, ValueError, ConnectionError) as e:
        raise ToolError(str(e))   # the runner sends this message back to the model


@beta_tool
def add_reminder(text: str, date: str) -> str:
    """Add a reminder to my list. This changes my reminders, so only use it when I asked for one.

    The date must be YYYY-MM-DD, from today up to 30 days ahead. It fails for a date in the past.

    Args:
        text: What the reminder is about.
        date: The day for the reminder, in YYYY-MM-DD format.
    """
    try:
        return json.dumps(toolbox.add_reminder(text, date))
    except (LookupError, ValueError, ConnectionError) as e:
        raise ToolError(str(e))   # the runner sends this message back to the model


# --- ask_with_runner ---------------------------------------------------------
def ask_with_runner(question):
    """Same job as ask(), but the SDK's Tool Runner runs the loop for us.

    The runner sends the question, runs any tools the model asks for, and keeps
    going until the model is done. It yields each reply as it goes.
    """
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=8000,
        system=SYSTEM,
        tools=[get_weather, get_my_trips, add_reminder],
        messages=[{"role": "user", "content": question}],
        max_iterations=MAX_STEPS,
    )

    last_message = None
    for message in runner:
        # Print each tool the model asked for. The runner runs it for us.
        for block in message.content:
            if block.type == "tool_use":
                print(f"  -> {block.name}({json.dumps(block.input)})")
        last_message = message

    # The last reply holds the final answer.
    texts = [block.text for block in last_message.content if block.type == "text"]
    return "\n".join(texts)


# --- main --------------------------------------------------------------------
def main():
    # argparse reads the options the user types after "python agent.py".
    parser = argparse.ArgumentParser(description="Personal assistant")
    parser.add_argument(
        "question",
        nargs="?",                     # optional: the question is a positional argument
        help='Your question, in quotes, like "What is the weather in Atlanta?"',
    )
    parser.add_argument(
        "--try-tools",
        action="store_true",           # True when the flag is present
        help="Call the tools directly to check they work (no model call).",
    )
    parser.add_argument(
        "--test",
        action="store_true",           # True when the flag is present
        help="Run the built-in test questions one after another.",
    )
    parser.add_argument(
        "--runner",
        action="store_true",           # True when the flag is present
        help="Use the SDK's Tool Runner instead of the hand-written loop.",
    )
    args = parser.parse_args()

    # Pick which loop answers: the hand-written ask() or the Tool Runner.
    answer_question = ask_with_runner if args.runner else ask

    if args.try_tools:
        print(run_tool("get_weather", {"city": "Atlanta"}))
        print(run_tool("get_my_trips", {}))
    elif args.test:
        # Ask each test question in turn, with a blank line between answers.
        for i, question in enumerate(TEST_QUESTIONS):
            if i > 0:
                print()
            print(f"You: {question}")
            answer = answer_question(question)
            print(f"Assistant: {answer}")
    elif args.question:
        print(f"You: {args.question}")
        answer = answer_question(args.question)
        print(f"Assistant: {answer}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
