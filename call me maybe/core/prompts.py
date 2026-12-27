"""Text contexts given to the model before each constrained generation."""

import json

from schema.models import FunctionDefinition


def _quote(text: str) -> str:
    """Write text as a JSON string.

    Requests are shown in the same escaped form as the expected answer, so
    the model can copy quotes and backslashes token by token.

    Args:
        text: Raw text.

    Returns:
        JSON string literal.
    """
    return json.dumps(text, ensure_ascii=False)


def selection_context(
    prompt: str,
    functions: list[FunctionDefinition],
) -> str:
    """Build the context ending where the function name is expected.

    Args:
        prompt: User request.
        functions: Available functions.

    Returns:
        Model context.
    """
    lines = ["Functions:"]
    for func in functions:
        params = ", ".join(func.parameters)
        lines.append(f"- {func.name}({params}): {func.description}")
    return "\n".join(lines) + (
        "\n\nChoose the function that best performs the request.\n"
        f"Request: {_quote(prompt)}\n"
        'Answer: {"name":'
    )


EXAMPLES = """Extract the function arguments from the request as JSON.

Function: book_table(restaurant: string, guests: integer, outside: boolean)
Description: Book a table in a restaurant.
Request: "Get us a table outdoors at Chez Marie for four people"
Arguments: {"restaurant": "Chez Marie", "guests": 4, "outside": true}

Function: mask_text(text: string, regex: string, symbol: string)
Description: Mask every match of a regex pattern in a text.
Request: "Mask the numbers of \\"Room a1b22c\\" with hash signs"
Arguments: {"text": "Room a1b22c", "regex": "[0-9]+", "symbol": "#"}

Function: save_note(folder: string, content: string)
Description: Save a note in a folder.
Request: "Put this in the ideas folder: Call \\"Bob\\" at 5!"
Arguments: {"folder": "ideas", "content": "Call \\"Bob\\" at 5!"}
"""


def arguments_context(prompt: str, function: FunctionDefinition) -> str:
    """Build the context ending where the arguments object is expected.

    Args:
        prompt: User request.
        function: Selected function.

    Returns:
        Model context.
    """
    params = ", ".join(
        f"{name}: {spec.type}" for name, spec in function.parameters.items()
    )
    return (
        f"{EXAMPLES}\n"
        f"Function: {function.name}({params})\n"
        f"Description: {function.description}\n"
        f"Request: {_quote(prompt)}\n"
        "Arguments: {"
    )
