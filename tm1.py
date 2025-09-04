# %%
# load configration file
from dotenv import load_dotenv

load_dotenv()

# create llm model
import os
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model

if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("Open Api Key가 없습니다.")

# model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
model = init_chat_model(
    model="openai:gpt-4o-mini", #gpt-5-mini
    temperature=0,
    streaming=True,
)


# %%
#define tool
# from langchain_tavily import TavilySearch
# web_tools = TavilySearch(max_results=3)
# tools = [web_tools]
# tool.invoke("노드에서 랭그래프 사용")

# %%
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain_community.utilities  import DuckDuckGoSearchAPIWrapper
from langgraph.prebuilt import ToolNode, tools_condition


@tool
def search(query:str):
    """Search using DuckDuckGo search engine."""
    print("===== query : ", query)
    search = DuckDuckGoSearchRun()
    another_result = search.run(query)
    return another_result

@tool
def search_api(query:str, num_results:int=3):
    """Search using DuckDuckGo API with customizable number of results."""
    search = DuckDuckGoSearchAPIWrapper()
    another_result = search.results(query=query, max_results=num_results)
    return another_result

tools = [search]
tool_node = ToolNode(tools=tools)

# rs = search_api("덕덕고 사용법", num_results=5)

# rs = search("덕덕고 사용법",)

# rs

# %%
from pyexpat.errors import messages
import re
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from IPython.display import Image, display, JSON

class State(TypedDict):
    """상태를 나타내는 클래스"""
    messages: Annotated[list, add_messages]
    
graph_builder = StateGraph(State)

llm_with_tools = model.bind_tools(tools)

def chatBot(state:State):
    print("==== call chatbot : ", state["messages"][-1])
    aiMessage = llm_with_tools.invoke(state["messages"])
    return {"messages": [aiMessage]}

def next_node(state:State):
    last_message = state["messages"][-1]
    print("==== call next_node : ", last_message)
    if isinstance(last_message, AIMessage) and getattr(last_message, "tool_calls", None):
        return "toolNode"
    else:
        return END
    

graph_builder.add_node("chatBot", chatBot)
graph_builder.add_node("toolNode", tool_node)

graph_builder.add_edge(START, "chatBot")
graph_builder.add_conditional_edges(
    "chatBot", 
    tools_condition,
    {
        "tools": "toolNode",
        END: END
    }
)
graph_builder.add_edge("toolNode", "chatBot")
graph = graph_builder.compile()


# display(Image(graph.get_graph(xray=True).draw_mermaid_png()))
# display(Image(graph.get_graph().draw_mermaid_png()))  
# display(graph.get_graph().to_json())

# %%
fin_state = graph.invoke({"messages":[HumanMessage(content="덕덕고 사용법")]})
for ustat in fin_state["messages"]:
    print(ustat)

# %%



