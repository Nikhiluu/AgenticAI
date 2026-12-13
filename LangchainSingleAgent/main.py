import os
from pathlib import Path

import certifi
import requests
import streamlit as st
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch


MODEL_NAME = "openai/gpt-oss-120b"

load_dotenv(Path(__file__).resolve().parent / ".env")
os.environ.setdefault("SSL_CERT_FILE", certifi.where())
st.set_page_config(page_title="Groq ReAct Agent")


@tool
def get_weather(city: str) -> str:
    """Get current weather for a city using WeatherStack."""
    api_key = os.getenv("WEATHERSTACK_API_KEY")
    if not api_key:
        raise ValueError("Set WEATHERSTACK_API_KEY in the .env file to use weather search.")

    response = requests.get(
        "https://api.weatherstack.com/current",
        params={"access_key": api_key, "query": city},
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise ValueError(data["error"].get("info", "WeatherStack request failed."))

    current = data["current"]
    location = data["location"]
    return (
        f"{location['name']}, {location['country']}: "
        f"{current['temperature']} C, {current['weather_descriptions'][0]}, "
        f"humidity {current['humidity']}%, wind {current['wind_speed']} km/h"
    )


@st.cache_resource
def build_agent(groq_api_key: str, tavily_api_key: str):
    os.environ["TAVILY_API_KEY"] = tavily_api_key
    model = ChatGroq(
        model=MODEL_NAME,
        api_key=groq_api_key,
        temperature=0,
    )
    tools = [get_weather, TavilySearch(max_results=3)]
    return create_agent(
        model=model,
        tools=tools,
        system_prompt=(
            "You are a helpful assistant. Use get_weather for current weather "
            "and tavily_search for current events or web research. Use tool "
            "results when needed and do not invent facts."
        ),
    )


st.title("Groq ReAct Agent")
st.caption("Ask about current weather or use Tavily to search the web.")

with st.sidebar:
    st.subheader("Tools")
    st.write("- WeatherStack: current weather")
    st.write("- Tavily: web search")
    if st.button("Clear conversation"):
        st.session_state.pop("chat_history", None)
        st.session_state.pop("agent_messages", None)
        st.rerun()

required_keys = ("GROQ_API_KEY", "TAVILY_API_KEY", "WEATHERSTACK_API_KEY")
missing_keys = [key for key in required_keys if not os.getenv(key)]
if missing_keys:
    st.error("Add the required API keys to a `.env` file in the project folder.")
    st.code("\n".join(f"{key}=your_key_here" for key in missing_keys))
    st.stop()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []

agent = build_agent(os.environ["GROQ_API_KEY"], os.environ["TAVILY_API_KEY"])

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Try: What's the weather in Tokyo?")
if prompt:
    st.session_state.chat_history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                previous_messages = st.session_state.agent_messages
                result = agent.invoke(
                    {
                        "messages": [
                            *previous_messages,
                            {"role": "user", "content": prompt},
                        ]
                    }
                )
                final_message = result["messages"][-1]
                answer = final_message.content
            except Exception as error:
                st.exception(error)
            else:
                st.markdown(answer)
                st.session_state.agent_messages = result["messages"]
                st.session_state.chat_history.append(
                    {"role": "assistant", "content": answer}
                )

                tool_messages = [
                    message
                    for message in result["messages"][len(previous_messages) + 1 :]
                    if getattr(message, "type", None) == "tool"
                ]
                if tool_messages:
                    with st.expander("Tool results"):
                        for message in tool_messages:
                            st.markdown(f"**{message.name}**")
                            st.write(message.content)
