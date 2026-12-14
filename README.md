# AskDB

**A conversational interface for querying SQL databases using natural language.**

AskDB is an AI-powered Text-to-SQL application built with LangChain, Groq (GPT-OSS 120B), and SQLAlchemy.

Users submit questions in plain English. A LangChain SQL agent inspects the connected database schema, generates SQL queries, executes them, and returns the results in a conversational format.

Supports both SQLite and MySQL.

> Natural language in. SQL execution. Conversational results out.

## What it does

- **Natural language querying:** Converts user questions into database queries without requiring manual SQL.
- **Schema-aware generation:** Inspects database tables and schema to construct relevant SQL.
- **Agent-driven execution:** Uses LangChain's SQL Agent and SQLDatabaseToolkit to generate and execute queries.
- **Multiple database support:** Connects to local SQLite databases or user-provided MySQL instances.
- **Conversational interface:** Provides an interactive Streamlit chat interface with retained conversation history.
- **Result interpretation:** Returns query results in natural language.

## Architecture

```mermaid id="askdb01"
flowchart TD
    A([User Question]) --> B[Streamlit Chat Interface]
    B --> C[LangChain SQL Agent]
    C <--> D[GPT-OSS 120B via Groq]
    C --> E[Database Schema Inspection]
    E --> F[SQL Query Generation]
    F --> G[SQLAlchemy Execution]
    G --> H[(SQLite / MySQL)]
    H --> I[Query Results]
    I --> C
    C --> J[Natural Language Response]
    J --> B
```

## Query Execution

| Stage | Implementation |
|---|---|
| User input | Streamlit chat interface |
| Agent orchestration | LangChain SQL Agent |
| LLM inference | GPT-OSS 120B (`openai/gpt-oss-120b`) via Groq |
| Schema inspection | SQLDatabaseToolkit |
| SQL generation | LLM-driven query generation |
| Database connectivity | SQLAlchemy |
| Supported databases | SQLite, MySQL |
| Result presentation | Conversational response in Streamlit |

## Example Queries

```sql
-- User asks:
Which students scored above 80 marks?

-- Agent-generated SQL:
SELECT *
FROM students
WHERE marks > 80;
```

The application executes the generated query and presents the returned records with a natural-language response.

Other supported query patterns include:

- Student counts and averages.
- Ranking records by marks.
- Filtering by age or other attributes.
- Aggregations across departments.
- Business queries such as sales totals and customer counts.

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python |
| LLM | GPT-OSS 120B via Groq |
| Inference API | Groq |
| Agent framework | LangChain |
| SQL agent tools | SQLDatabaseToolkit |
| Database abstraction | SQLAlchemy |
| Databases | SQLite, MySQL |
| Interface | Streamlit |
| Configuration | Python dotenv |

## Project Structure

```text
AskDB/
│
├── app.py
│   Streamlit application
│   Database selection, chat interface,
│   and agent interaction
│
├── student.db
│   Sample SQLite database
│
├── requirements.txt
│   Python dependencies
│
├── .env.example
│   Environment variable template
│
├── .gitignore
└── README.md
```

## Running Locally

**Requirements:** Python, Groq API key, and MySQL credentials if using MySQL mode.

```bash
git clone https://github.com/yourusername/agentic-text-to-sql-llm.git
cd agentic-text-to-sql-llm

python -m venv venv
```

Activate the environment:

```bash
# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure `.env`:

```env
GROQ_API_KEY=your_groq_api_key
```

Launch:

```bash
streamlit run app.py
```

Select SQLite or provide MySQL connection details through the application interface.

## Engineering Considerations

- **Schema-driven generation:** The agent inspects the connected database before generating queries.
- **Database abstraction:** SQLAlchemy provides connectivity across SQLite and MySQL.
- **Agent-based workflow:** Schema inspection, SQL generation, and query execution are coordinated through LangChain's SQL agent.
- **Conversational interaction:** Users can submit successive questions through a persistent chat interface.

## Limitations and Next Steps

AskDB is a prototype demonstrating LLM-driven database interaction. Potential improvements include:

- SQL validation and query guardrails.
- Read-only database permissions and restricted query execution.
- Role-based access control.
- PostgreSQL support.
- Query result visualisation and CSV export.
- Multi-database connection management.
- Semantic caching and query optimisation.
- Automated evaluation of SQL accuracy and execution success.
