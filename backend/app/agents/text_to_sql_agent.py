from app.agents.sql_agent import SQLAgent
from app.services.llm_service import LLMService
import re


# 🔒 Whitelisted clothing/design tables only
ALLOWED_TABLES = {
    "dress_designs",
    "dresses",
    "fabrics",
    "colors",
    "style_rules",  # ✅ NEW
}


class TextToSQLAgent:

    def __init__(self):
        self.db = SQLAgent()
        self.llm = LLMService()

    # ------------------------------------------------
    # MAIN ENTRY
    # ------------------------------------------------

    async def run(self, user_query: str):

        schema_context = self._get_schema_context()

        system_prompt = f"""
You are a PostgreSQL SQL generator
for a clothing design database.

Schema:
{schema_context}

Rules:
- Only query clothing/design tables
- Only SELECT queries
- No system tables
- Add LIMIT 50 if missing
- Return SQL inside ```sql``` block
"""

        llm_response = await self.llm.generate_response(
            message=user_query,
            history=[],
            system_prompt=system_prompt,
        )

        sql = self._extract_sql(llm_response)

        if not self._validate(sql):
            return {"error": "Query not allowed"}

        result = await self.db.run_raw_query(sql)

        return {
            "sql": sql,
            "data": result,
        }

    # ------------------------------------------------
    # SQL EXTRACTION
    # ------------------------------------------------

    def _extract_sql(self, text: str) -> str:

        start = text.find("```sql")
        end = text.find("```", start + 1)

        if start == -1 or end == -1:
            raise ValueError(f"SQL not found in response:\n{text}")

        sql = text[start + 6:end].strip()

        # Remove trailing semicolon
        if sql.endswith(";"):
            sql = sql[:-1].strip()

        # Normalize whitespace
        sql = " ".join(sql.split())

        # Enforce LIMIT
        if "LIMIT" not in sql.upper():
            sql += " LIMIT 50"

        return sql

    # ------------------------------------------------
    # SAFETY VALIDATION
    # ------------------------------------------------

    def _validate(self, query: str) -> bool:

        q = query.upper()

        # Only SELECT allowed
        if not q.startswith("SELECT"):
            return False

        # Block destructive commands
        forbidden = [
            "DROP",
            "DELETE",
            "UPDATE",
            "INSERT",
            "ALTER",
            "TRUNCATE",
        ]

        if any(word in q for word in forbidden):
            return False

        # Extract table names (handles aliases like: dresses d)
        tables = set(
            re.findall(r"\bFROM\s+(\w+)", query, re.I)
            + re.findall(r"\bJOIN\s+(\w+)", query, re.I)
        )

        # Enforce whitelist
        return tables.issubset(ALLOWED_TABLES)

    # ------------------------------------------------
    # SCHEMA CONTEXT
    # ------------------------------------------------

    def _get_schema_context(self) -> str:
        return """
TABLE dress_designs
- id
- session_id
- created_at
- preferences

TABLE fabrics
- id
- name
- properties
- best_for

TABLE colors
- id
- name

TABLE dresses
- id
- name
- category
- occasion
- fabric_id → fabrics.id
- color_id → colors.id
- season
- style
- price
- description

TABLE style_rules
- id
- occasion
- season
- body_type
- recommended_style
- notes

RELATIONSHIPS:
- dresses.fabric_id joins fabrics.id
- dresses.color_id joins colors.id
"""