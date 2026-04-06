import sys
import os
import json
from groq import Groq
from dotenv import load_dotenv
import gradio as gr

load_dotenv()
sys.path.insert(0, 'server')

from tools import (
    search_restaurants,
    aggregate_stats,
    get_top_restaurants,
    compare_areas
)

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_restaurants",
            "description": "Search for restaurants in Bengaluru based on filters like location, cuisine, budget, and rating.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "Neighbourhood e.g. Koramangala, Indiranagar, BTM, HSR, Whitefield"},
                    "cuisine": {"type": "string", "description": "Cuisine type e.g. North Indian, Chinese, Italian, South Indian"},
                    "max_cost": {"type": "integer", "description": "Maximum cost in INR for two people"},
                    "min_rating": {"type": "number", "description": "Minimum rating out of 5.0"},
                    "online_order": {"type": "boolean", "description": "True if must accept online orders"},
                    "book_table": {"type": "boolean", "description": "True if must allow table booking"},
                    "limit": {"type": "integer", "description": "Number of results, default 5"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "aggregate_stats",
            "description": "Get aggregated statistics grouped by location, cuisine, or restaurant type. Use for analytical questions about averages, counts, and comparisons.",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_by": {
                        "type": "string",
                        "enum": ["location", "cuisines", "rest_type",
                                 "meal_type", "area"],
                        "description": "Column to group results by"
                    },
                    "location": {"type": "string", "description": "Optional location filter"},
                    "cuisine": {"type": "string", "description": "Optional cuisine filter"}
                },
                "required": ["group_by"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_restaurants",
            "description": "Get top rated restaurants using reliability score combining rating and votes. Use for best restaurants questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "area": {"type": "string", "description": "Neighbourhood to search in"},
                    "cuisine": {"type": "string", "description": "Cuisine type filter"},
                    "min_votes": {"type": "integer", "description": "Minimum votes for reliability, default 50"},
                    "top_n": {"type": "integer", "description": "Number of results, default 5"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_areas",
            "description": "Compare two Bengaluru neighbourhoods on rating, cost, cuisine variety and online ordering. Use for versus questions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "area_1": {"type": "string", "description": "First neighbourhood"},
                    "area_2": {"type": "string", "description": "Second neighbourhood"}
                },
                "required": ["area_1", "area_2"]
            }
        }
    }
]


def execute_tool(tool_name: str, tool_args: dict) -> str:
    if tool_name == "search_restaurants":
        return search_restaurants(**tool_args)
    elif tool_name == "aggregate_stats":
        return aggregate_stats(**tool_args)
    elif tool_name == "get_top_restaurants":
        return get_top_restaurants(**tool_args)
    elif tool_name == "compare_areas":
        return compare_areas(**tool_args)
    else:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})


def chat(user_message: str, history: list) -> str:
    if not user_message.strip():
        return "Please ask me something about Bengaluru restaurants!"

    messages = [
        {
            "role": "system",
            "content": (
                "You are ZomatoLens, an AI assistant that helps users "
                "explore Bengaluru restaurant data from Zomato. You have "
                "access to real data of 12,132 restaurants across Bengaluru. "
                "Always use the available tools to answer questions with real "
                "data. Be conversational, helpful and specific. When listing "
                "restaurants, format them clearly with name, rating, cost and "
                "location. Areas include: Koramangala, Indiranagar, BTM, HSR, "
                "Whitefield, Marathahalli, JP Nagar, Jayanagar, Bellandur, "
                "Electronic City, Bannerghatta Road and many more. "
                "Always answer in a friendly, helpful tone."
            )
        }
    ]

    for human, assistant in history:
        messages.append({"role": "user", "content": human})
        messages.append({"role": "assistant", "content": assistant})

    messages.append({"role": "user", "content": user_message})

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=2000
        )

        message = response.choices[0].message

        if message.tool_calls:
            messages.append({
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in message.tool_calls
                ]
            })

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                tool_result = execute_tool(tool_name, tool_args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result
                })

            final_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                max_tokens=2000
            )
            return final_response.choices[0].message.content

        return message.content

    except Exception as e:
        return f"Error: {str(e)}"


def respond(message, history):
    bot_response = chat(message, history)
    history.append((message, bot_response))
    return "", history


SAMPLE_QUESTIONS = [
    "Best restaurants in Koramangala?",
    "Compare Indiranagar and BTM",
    "North Indian in HSR under ₹400",
    "Top rated areas in Bengaluru?",
    "Best Chinese in Whitefield?",
    "Table booking in Jayanagar?",
]

with gr.Blocks(
    title="ZomatoLens",
    theme=gr.themes.Soft(),
    css="""
    .gradio-container { max-width: 780px !important; margin: auto !important; }
    footer { display: none !important; }
    """
) as demo:

    gr.Markdown("""
    # ZomatoLens
    ### Natural language analytics for 12,132 Bengaluru restaurants
    Ask anything about restaurants — ratings, costs, cuisines, area comparisons.
    """)

    chatbot = gr.Chatbot(
        height=420,
        show_label=False,
        bubble_full_width=False,
        placeholder="Ask me about Bengaluru restaurants..."
    )

    with gr.Row():
        msg = gr.Textbox(
            placeholder="e.g. Best restaurants in Koramangala under ₹500",
            show_label=False,
            scale=5
        )
        send_btn = gr.Button("Ask →", variant="primary", scale=1, min_width=80)

    gr.Markdown("**Try these:**")
    with gr.Row():
        for q in SAMPLE_QUESTIONS[:3]:
            gr.Button(q, size="sm").click(fn=lambda x=q: x, outputs=msg)
    with gr.Row():
        for q in SAMPLE_QUESTIONS[3:]:
            gr.Button(q, size="sm").click(fn=lambda x=q: x, outputs=msg)

    gr.Markdown("""
    ---
    Built with **Python · PostgreSQL · MCP · Groq Llama 3.1 · Gradio** |
    Data: Zomato Bangalore Dataset
    """)

    msg.submit(respond, [msg, chatbot], [msg, chatbot])
    send_btn.click(respond, [msg, chatbot], [msg, chatbot])

if __name__ == "__main__":
    demo.launch(share=True)