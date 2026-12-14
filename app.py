import sqlite3
from pathlib import Path

import streamlit as st
from langchain_community.agent_toolkits import SQLDatabaseToolkit, create_sql_agent
from langchain_community.agent_toolkits.sql.prompt import SQL_PREFIX
from langchain_community.callbacks.streamlit import StreamlitCallbackHandler
from langchain_community.utilities import SQLDatabase
from langchain_groq import ChatGroq
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

st.set_page_config(page_title="AskDB: Chat with your SQL database", page_icon="🦜")
st.title("🦜 AskDB: Chat with your SQL database")

LOCALDB = "USE_LOCALDB"
MYSQL = "USE_MYSQL"
MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
HISTORY_TURNS = 3  # earlier question/answer pairs sent with each new question

READ_ONLY_RULES = (
    "\n\nYou are a READ-ONLY assistant. Only ever run SELECT queries. "
    "Never run INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE or any other "
    "statement that changes data or schema, even if the user asks you to. "
    "If asked to change data, politely refuse and explain that AskDB is read-only."
)

DEFAULT_OFF_TOPIC = (
    'If the question does not seem related to the database, just return "I don\'t know" as the answer.'
)
OFF_TOPIC_RULE = (
    "If the question is not about this database (for example jokes, general knowledge "
    "or chit-chat), do not query the database. Reply in one friendly sentence that you "
    "can only answer questions about this database, and suggest one example question "
    "based on the tables you can see."
)
AGENT_PREFIX = SQL_PREFIX.replace(DEFAULT_OFF_TOPIC, OFF_TOPIC_RULE) + READ_ONLY_RULES

# ---------- Sidebar ----------
radio_opt = ["Use SQLite 3 database (student.db)", "Connect to your MySQL database"]
selected_opt = st.sidebar.radio("Choose the database to chat with", options=radio_opt)

mysql_host = mysql_user = mysql_password = mysql_db = None
if radio_opt.index(selected_opt) == 1:
    db_choice = MYSQL
    mysql_host = st.sidebar.text_input("MySQL host")
    mysql_user = st.sidebar.text_input("MySQL user")
    mysql_password = st.sidebar.text_input("MySQL password", type="password")
    mysql_db = st.sidebar.text_input("MySQL database")
    st.sidebar.caption(
        "Tip: connect with a MySQL user that only has SELECT permission. "
        "The database must be reachable from the internet."
    )
else:
    db_choice = LOCALDB

api_key = st.sidebar.text_input("Groq API key", type="password")
model = st.sidebar.selectbox("Model", MODELS)

if not api_key:
    st.info("Please add your Groq API key in the sidebar.")
    st.stop()

if db_choice == MYSQL and not (
    mysql_host and mysql_user and mysql_password and mysql_db
):
    st.info("Please provide all MySQL connection details in the sidebar.")
    st.stop()


# ---------- Database and agent ----------
def configure_db(
    db_choice, mysql_host=None, mysql_user=None, mysql_password=None, mysql_db=None
):
    if db_choice == LOCALDB:
        dbfilepath = (Path(__file__).parent / "student.db").absolute()
        creator = lambda: sqlite3.connect(f"file:{dbfilepath}?mode=ro", uri=True)
        return SQLDatabase(create_engine("sqlite:///", creator=creator))

    # URL.create escapes special characters (@, #, /) in the password
    url = URL.create(
        "mysql+mysqlconnector",
        username=mysql_user,
        password=mysql_password,
        host=mysql_host,
        database=mysql_db,
    )
    return SQLDatabase(create_engine(url))


@st.cache_resource(ttl="2h", show_spinner="Connecting to the database...")
def build_agent(
    api_key, model, db_choice, mysql_host, mysql_user, mysql_password, mysql_db
):
    """Built once per key/model/database instead of on every Streamlit rerun."""
    llm = ChatGroq(api_key=api_key, model=model, temperature=0)
    db = configure_db(db_choice, mysql_host, mysql_user, mysql_password, mysql_db)
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    return create_sql_agent(
        llm=llm,
        toolkit=toolkit,
        agent_type="tool-calling",
        prefix=AGENT_PREFIX,
        max_iterations=10,
        agent_executor_kwargs={
            "return_intermediate_steps": True,
            "handle_parsing_errors": True,
        },
        verbose=True,
    )


def extract_sql(intermediate_steps):
    """Return every SQL query the agent ran, in order."""
    queries = []
    for action, _observation in intermediate_steps:
        if action.tool == "sql_db_query":
            tool_input = action.tool_input
            query = (
                tool_input.get("query") if isinstance(tool_input, dict) else tool_input
            )
            if query:
                queries.append(query.strip())
    return queries


def with_history(question, messages):
    """Prefix the question with recent turns so follow-up questions work."""
    past = [m for m in messages[1:] if m["role"] in ("user", "assistant")]
    past = past[-HISTORY_TURNS * 2 :]
    if not past:
        return question
    history = "\n".join(f"{m['role'].title()}: {m['content']}" for m in past)
    return (
        f"Conversation so far:\n{history}\n\n"
        f"Current question (use the conversation for context if it is a follow-up): {question}"
    )


try:
    agent = build_agent(
        api_key, model, db_choice, mysql_host, mysql_user, mysql_password, mysql_db
    )
except Exception as e:
    st.error(f"Could not connect to the database: {e}")
    st.stop()


# ---------- Chat ----------
if "messages" not in st.session_state or st.sidebar.button("Clear message history"):
    st.session_state["messages"] = [
        {"role": "assistant", "content": "How can I help you?"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])
        for sql in msg.get("sql", []):
            with st.expander("SQL query run"):
                st.code(sql, language="sql")

user_query = st.chat_input(placeholder="Ask anything about the database")

if user_query:
    agent_input = with_history(user_query, st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": user_query})
    st.chat_message("user").write(user_query)

    with st.chat_message("assistant"):
        streamlit_callback = StreamlitCallbackHandler(st.container())
        try:
            result = agent.invoke(
                {"input": agent_input}, {"callbacks": [streamlit_callback]}
            )
            response = result["output"]
            queries = extract_sql(result.get("intermediate_steps", []))
        except Exception as e:
            message = str(e)
            if "401" in message or "invalid_api_key" in message.lower():
                response = (
                    "Your Groq API key was rejected. Please check it in the sidebar."
                )
            elif "429" in message or "rate limit" in message.lower():
                response = (
                    "Groq's rate limit was hit. Please wait a moment and try again."
                )
            else:
                response = f"Sorry, something went wrong: {message}"
            queries = []
            st.error(response)
        else:
            st.write(response)

        for sql in queries:
            with st.expander("SQL query run"):
                st.code(sql, language="sql")

        st.session_state.messages.append(
            {"role": "assistant", "content": response, "sql": queries}
        )
