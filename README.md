# QueryPilot AI 🤖

### Natural Language to SQL AI Agent

QueryPilot AI is an AI-powered application that allows users to interact with their databases using simple English instead of writing SQL queries manually.

Users can upload CSV and Excel datasets, store them in a MySQL-compatible database, ask questions in natural language, and receive automatically generated SQL queries and results.

## 🚀 Features

- **Dataset Upload:** Upload CSV, XLSX and XLS files.
- **Database Integration:** Automatically store uploaded datasets as database tables.
- **AI-Powered SQL Generation:** Convert natural-language questions into SQL using Google Gemini.
- **SQL Validation:** Validate generated SQL queries using SQLGlot.
- **Read-Only Query Execution:** Execute validated queries through a separate read-only database connection.
- **Dataset Management:** View available datasets and delete them with confirmation.
- **Dataset Exploration:** Preview records, inspect column structures and analyse missing values.
- **Query Results:** Display SQL query results in an interactive table.
- **Export Results:** Download query results in CSV and Excel formats.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| AI Model | Google Gemini |
| Database | MySQL / TiDB Cloud |
| Database Connectivity | SQLAlchemy, PyMySQL |
| Data Processing | Pandas |
| SQL Validation | SQLGlot |
| Excel Support | OpenPyXL, xlrd |
| Configuration | Python-dotenv |

## 🏗️ Project Architecture

1. User uploads a dataset through the Streamlit interface.
2. Pandas processes and validates the uploaded file.
3. SQLAlchemy stores the dataset in the database.
4. User asks a question in natural language.
5. The application retrieves the database schema.
6. Google Gemini generates an appropriate SQL query.
7. SQLGlot validates the generated query.
8. The validated query is executed through the read-only database connection.
9. Query results are displayed and can be downloaded.

## 📁 Project Structure

```text
QueryPilot-AI/
│
├── app/
│   ├── agent/
│   │   ├── llm.py
│   │   ├── sql_generator.py
│   │   ├── sql_validator.py
│   │   └── test_gemini.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── readonly_connection.py
│   │   ├── pandas_to_mysql.py
│   │   ├── query_executor.py
│   │   ├── db_tools.py
│   │   ├── table_manager.py
│   │   └── ui/
│   │       └── streamlit_app.py
│   │
│   └── tools/
│
├── data/
├── docs/
├── tests/
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Malik-Amber/QueryPilot-AI.git

cd QueryPilot-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Configure your local database and Gemini API credentials using the following variable names:

```env
DATABASE_ENV=local

DB_HOST=localhost
DB_PORT=3306
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=your_database_name

READONLY_DB_USER=your_readonly_user
READONLY_DB_PASSWORD=your_readonly_password
READONLY_DB_NAME=your_database_name

GEMINI_API_KEY=your_gemini_api_key
```

Never commit your `.env` file or expose your API keys and database credentials.

### 5. Run the application

```bash
python -m streamlit run app/database/ui/streamlit_app.py
```

The application will open in your browser.

## 🔐 Security

- Generated SQL queries are validated before execution.
- Database query execution uses a separate read-only connection.
- Database credentials and API keys are stored outside the source code.
- File uploads have size and data validation limits.

## 📌 Future Improvements

- Cloud deployment and hosted application access.
- Automated unit and integration testing.
- Improved SQL error handling and recovery.
- Query history and monitoring.
- Enhanced schema understanding and AI agent capabilities.

## 👨‍💻 Author

**Malik Amber**

- [GitHub](https://github.com/Malik-Amber)
- [LinkedIn](https://linkedin.com/in/malik-amber)

---

*QueryPilot AI – Making database interaction simpler through Generative AI.*