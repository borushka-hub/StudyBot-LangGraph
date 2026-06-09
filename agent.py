
import os
import streamlit as st
import wikipedia
from typing import Annotated, List, TypedDict
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import tools_condition
from langgraph.checkpoint.memory import InMemorySaver

# Підтягуємо ключ із секретів Streamlit
os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]

def add_notes(prev: List[str], new: List[str]) -> List[str]:
    return (prev or []) + (new or [])

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    notes: Annotated[List[str], add_notes]

@tool
def add_note(text: str) -> str:
    '''Додає текстову нотатку до списку вивчених тем.'''
    return f"Нотатку додано: {text}"

@tool
def list_notes(notes_dummy: str = "") -> str:
    '''Повертає список всіх нотаток.'''
    return "Виконується зчитування нотаток зі стану..."

@tool
def study_plan(topic: str, days: int) -> str:
    '''Генерує простий навчальний план на задану кількість днів.'''
    if days <= 0: return "Помилка: кількість днів має бути > 0."
    lines = [f"День {i}: вивчення '{topic}' (Частина {i})" for i in range(1, days + 1)]
    return "Пропонований план:\n" + "\n".join(lines)

@tool
def wikipedia_search(query: str) -> str:
    '''Шукає терміни у Вікіпедії.'''
    try:
        wikipedia.set_lang("uk")
        return wikipedia.summary(query, sentences=2)
    except:
        return f"Не вдалося знайти '{query}' у Вікіпедії."

tools = [add_note, list_notes, study_plan, wikipedia_search]
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1).bind_tools(tools)

def agent_node(state: AgentState):
    current_notes = state.get("notes", [])
    notes_str = "\n- ".join(current_notes) if current_notes else "Поки немає."
    sys_msg = SystemMessage(content=(
        "Ти StudyBot — навчальний асистент у веб-додатку.\n"
        f"Твої поточні нотатки щодо знань користувача:\n- {notes_str}\n"
        "Спілкуйся дружньо, форматуй текст красиво (Markdown)."
    ))
    response = llm.invoke([sys_msg] + state["messages"])
    return {"messages": [response]}

def execute_tools(state: AgentState):
    messages = state["messages"]
    last_message = messages[-1]
    outputs, new_notes = [], []
    current_notes = state.get("notes", [])
    
    for tc in last_message.tool_calls:
        t_name, args = tc["name"], tc["args"]
        if t_name == "add_note":
            res = add_note.invoke(args)
            new_notes.append(args.get("text", "Нотатка"))
        elif t_name == "list_notes":
            res = "Нотаток немає." if not current_notes else "Твої нотатки:\n- " + "\n- ".join(current_notes)
        elif t_name == "study_plan": res = study_plan.invoke(args)
        elif t_name == "wikipedia_search": res = wikipedia_search.invoke(args)
        outputs.append(ToolMessage(content=str(res), tool_call_id=tc["id"], name=t_name))
        
    return {"messages": outputs, "notes": new_notes}

# Створюємо граф
builder = StateGraph(AgentState)
builder.add_node("agent", agent_node)
builder.add_node("tools", execute_tools)
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")

memory = InMemorySaver()
app_graph = builder.compile(checkpointer=memory)

def run_agent(user_input: str, thread_id: str):
    '''Запускає агента та повертає його відповідь.'''
    config = {"configurable": {"thread_id": thread_id}}
    events = app_graph.stream({"messages": [("user", user_input)]}, config, stream_mode="values")
    
    # Витягуємо останнє повідомлення АІ
    final_response = ""
    for event in events:
        msg = event["messages"][-1]
        if msg.type == "ai" and msg.content:
            final_response = msg.content
            
    # Також повертаємо актуальні нотатки зі стану
    current_state = app_graph.get_state(config).values
    notes = current_state.get('notes', [])
    
    return final_response, notes
