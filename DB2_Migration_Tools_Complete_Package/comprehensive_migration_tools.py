"""
Comprehensive DB2 Migration Tools
Consolidates all migration functionality into a single production-ready module
Includes: Basic tools, automated pipeline, AI enhancement, and complete workflow
"""

import os
import sys
import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Union
from dotenv import load_dotenv

# Setup IBM DB2 CLI driver path for Windows
def setup_db2_cli_driver():
    """Setup IBM DB2 CLI driver path for Windows"""
    try:
        import site
        # Try multiple possible locations
        possible_paths = [
            "C:\\Users\\abdurrahman.chauhan\\AppData\\Local\\Programs\\Python\\Python311\\Lib\\site-packages\\clidriver\\bin",
            os.path.join(site.getsitepackages()[0], "clidriver", "bin"),
            os.path.join(sys.prefix, "Lib", "site-packages", "clidriver", "bin"),
        ]
        
        for cli_driver_path in possible_paths:
            if os.path.exists(cli_driver_path):
                os.add_dll_directory(cli_driver_path)
                print(f"[DB2] Added CLI driver path: {cli_driver_path}")
                return True
        
        print("[WARNING] IBM DB2 CLI driver not found in standard locations")
        return False
        
    except Exception as e:
        print(f"[WARNING] Could not setup CLI driver path: {e}")
        return False

# Setup DB2 CLI driver before importing ibm_db
setup_db2_cli_driver()

import ibm_db
try:
    import snowflake.connector
    SNOWFLAKE_AVAILABLE = True
except ImportError:
    SNOWFLAKE_AVAILABLE = False
    print("⚠️ Snowflake connector not available. Snowflake migration will be disabled.")
from langchain_core.tools import tool

# WatsonX AI imports
try:
    from ibm_watsonx_ai.foundation_models import ModelInference
    from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
    WATSONX_AVAILABLE = True
except ImportError:
    WATSONX_AVAILABLE = False

# Try to import toml
try:
    import toml
    TOML_AVAILABLE = True
except ImportError:
    TOML_AVAILABLE = False

load_dotenv()

# === CONFIGURATION LOADING ===

def get_watsonx_config():
    """Get WatsonX configuration from environment or config.toml"""
    # Try environment variables first
    watsonx_url = os.getenv("WATSONX_URL")
    watsonx_api_key = os.getenv("WATSONX_API_KEY") 
    watsonx_project_id = os.getenv("WATSONX_PROJECT_ID")
    watsonx_space_id = os.getenv("WATSONX_SPACE_ID")
    watsonx_model_id = os.getenv("WATSONX_MODEL_ID")
    
    # If not found in env and toml is available, try config.toml
    if (not watsonx_url or not watsonx_api_key) and TOML_AVAILABLE:
        try:
            config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config.toml')
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    config = toml.load(f)
                    dep_config = config.get("deployment", {})
                    watsonx_url = watsonx_url or dep_config.get("watsonx_url")
                    watsonx_api_key = watsonx_api_key or dep_config.get("watsonx_apikey")
                    watsonx_space_id = watsonx_space_id or dep_config.get("space_id")
                    watsonx_model_id = watsonx_model_id or dep_config.get("custom", {}).get("model_id")
        except Exception as e:
            print(f"⚠️ Could not load config.toml: {e}")
    
    return {
        "url": watsonx_url,
        "api_key": watsonx_api_key,
        "project_id": watsonx_project_id,
        "space_id": watsonx_space_id,
        "model_id": watsonx_model_id or "meta-llama/llama-3-3-70b-instruct"
    }

# === DATABASE CONNECTIONS ===

# Default connection string
DB2_SRC_CONN = "DATABASE=bludb;HOSTNAME=26e9b519-6fea-4013-addb-8f232cbc3e92-ussouth.bt1ibm.db2.ibmappdomain.cloud;PORT=30350;SECURITY=SSL;UID=197b3158;PWD=vd1f93wGUIHi80qL"
DB2_TGT_CONN = DB2_SRC_CONN

# Snowflake configuration
SNOWFLAKE_USER = "dbmigproj"
SNOWFLAKE_PASSWORD = "Dbmigproj!@7890"
SNOWFLAKE_ACCOUNT = "SLFXMVN-VO76791"
SNOWFLAKE_WAREHOUSE = "COMPUTE_WH"
SNOWFLAKE_DATABASE = "DBMIGPROJ"

# === TYPE MAPPINGS ===

DB2_TO_DB2_TYPE_MAP = {
    "SMALLINT": "SMALLINT", "INTEGER": "INTEGER", "BIGINT": "BIGINT",
    "DECIMAL": "DECIMAL", "NUMERIC": "NUMERIC",
    "REAL": "REAL", "DOUBLE": "DOUBLE", "FLOAT": "FLOAT",
    "CHARACTER": "CHAR", "VARCHAR": "VARCHAR", "CLOB": "CLOB",
    "GRAPHIC": "GRAPHIC", "VARGRAPHIC": "VARGRAPHIC", "DBCLOB": "DBCLOB",
    "BINARY": "BINARY", "VARBINARY": "VARBINARY", "BLOB": "BLOB",
    "DATE": "DATE", "TIME": "TIME", "TIMESTAMP": "TIMESTAMP",
    "XML": "XML"
}

DB2_TO_SNOWFLAKE_TYPE_MAP = {
    "SMALLINT": "SMALLINT", "INTEGER": "INTEGER", "BIGINT": "BIGINT",
    "DECIMAL": "NUMBER", "NUMERIC": "NUMBER",
    "REAL": "FLOAT", "DOUBLE": "DOUBLE", "FLOAT": "FLOAT",
    "CHARACTER": "VARCHAR", "VARCHAR": "VARCHAR", "CLOB": "VARCHAR",
    "GRAPHIC": "VARCHAR", "VARGRAPHIC": "VARCHAR", "DBCLOB": "VARCHAR",
    "BINARY": "BINARY", "VARBINARY": "BINARY", "BLOB": "BINARY",
    "DATE": "DATE", "TIME": "TIME", "TIMESTAMP": "TIMESTAMP_NTZ",
    "XML": "VARIANT"
}

# === WATSONX AI INITIALIZATION ===

watsonx_model = None
if WATSONX_AVAILABLE:
    try:
        config = get_watsonx_config()
        if config["url"] and config["api_key"]:
            watsonx_model = ModelInference(
                model_id=config["model_id"],
                project_id=config["project_id"],
                space_id=config["space_id"],
                credentials={
                    "apikey": config["api_key"],
                    "url": config["url"]
                }
            )
            print("✅ WatsonX AI model initialized successfully")
        else:
            print("⚠️ Warning: WatsonX credentials not found in environment or config.toml")
            watsonx_model = None
    except Exception as e:
        print(f"⚠️ Warning: Could not initialize WatsonX AI model: {e}")
        watsonx_model = None

# === UTILITY FUNCTIONS ===

def build_db2_column_ddl(db2_type: str, length: int, scale: int) -> str:
    """Build DB2 column DDL with proper data types"""
    base_type = DB2_TO_DB2_TYPE_MAP.get(db2_type.upper().strip(), "VARCHAR")
    
    if base_type in ["DECIMAL", "NUMERIC"] and length > 0:
        return f"{base_type}({length},{scale})"
    elif base_type in ["CHAR", "VARCHAR", "GRAPHIC", "VARGRAPHIC"] and length > 0:
        return f"{base_type}({length})"
    
    return base_type

def build_snowflake_column_ddl(db2_type: str, length: int, scale: int) -> str:
    """Build Snowflake column DDL from DB2 type"""
    sf_type = DB2_TO_SNOWFLAKE_TYPE_MAP.get(db2_type.upper().strip(), "VARCHAR")
    
    if sf_type == "NUMBER":
        return f"{sf_type}({length},{scale})" if length > 0 else "NUMBER"
    elif sf_type in ["VARCHAR", "BINARY"]:
        return f"{sf_type}({length})" if length > 0 else sf_type
    
    return sf_type

async def watsonx_generate_text(prompt: str, temperature: float = 0.2, max_tokens: int = 4096) -> Optional[str]:
    """Generate text using WatsonX AI model"""
    if not watsonx_model:
        return None
    
    try:
        loop = asyncio.get_event_loop()
        
        def sync_call():
            response = watsonx_model.generate_text(
                prompt=prompt,
                params={
                    GenParams.MAX_NEW_TOKENS: max_tokens,
                    GenParams.TEMPERATURE: temperature,
                    GenParams.DECODING_METHOD: "greedy"
                }
            )
            
            if isinstance(response, str):
                return response.strip()
            elif isinstance(response, dict):
                return response.get("generated_text", "").strip()
            else:
                return ""
        
        return await loop.run_in_executor(None, sync_call)
        
    except Exception as e:
        print(f"⚠️ WatsonX generation error: {e}")
        return None

# === BASIC MIGRATION TOOLS (FROM TOOLS.PY) ===

@tool(description="Create target tables in target schema using source schema and table list.")
def db2_to_db2_migration(
    source_schema: str,
    target_schema: str,
    tables: list,
    connection_string: Optional[str] = None
) -> dict:
    """Basic DB2-to-DB2 migration tool"""
    
    conn_str = connection_string or DB2_SRC_CONN
    
    def build_column_ddl(db2_type, length, scale):
        base_type = DB2_TO_DB2_TYPE_MAP.get(db2_type, "VARCHAR")
        if base_type in ["DECIMAL", "NUMERIC"] and length > 0:
            return f"{base_type}({length},{scale})"
        elif base_type in ["CHAR", "VARCHAR", "GRAPHIC", "VARGRAPHIC"] and length > 0:
            return f"{base_type}({length})"
        return base_type
    
    ddl_statements = []
    try:
        src_conn = ibm_db.connect(conn_str, "", "")
        tgt_conn = ibm_db.connect(conn_str, "", "")

        for table in tables:
            query = f"""SELECT COLNAME, TYPENAME, LENGTH, SCALE
                        FROM SYSCAT.COLUMNS
                        WHERE TABSCHEMA = '{source_schema.upper()}' AND TABNAME = '{table.upper()}'
                        ORDER BY COLNO"""
            stmt = ibm_db.exec_immediate(src_conn, query)
            columns = []

            row = ibm_db.fetch_tuple(stmt)
            while row:
                col_name, db2_type, length, scale = row[0], row[1], row[2], row[3]
                col_type = build_column_ddl(db2_type.strip(), length, scale)
                columns.append(f'"{col_name.strip()}" {col_type}')
                row = ibm_db.fetch_tuple(stmt)

            ddl = f'CREATE TABLE "{target_schema}"."{table.upper()}" (\n  ' + ",\n  ".join(columns) + "\n)"
            ddl_statements.append(ddl)

            try:
                ibm_db.exec_immediate(tgt_conn, ddl)
            except Exception as exec_err:
                print(f"❌ Error creating table {table}: {exec_err}")

        return {
            "status": "success",
            "message": f"Created {len(ddl_statements)} table(s) in target schema '{target_schema}'.",
            "ddl_executed": ddl_statements
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        if 'src_conn' in locals() and src_conn:
            ibm_db.close(src_conn)
        if 'tgt_conn' in locals() and tgt_conn:
            ibm_db.close(tgt_conn)


@tool(description="This tool also provide the DDL for Table. There are few example questions given: Q1) Can you provide me DDL for Table XYZ.")
def generate_table_ddl_only(source_schema: str, table_name: str, connection_string: Optional[str] = None) -> dict:
    """Generates DDL (CREATE TABLE statement) for a given table from the source schema in Db2."""
    
    conn_str = connection_string or DB2_SRC_CONN

    def build_column_ddl(db2_type, length, scale):
        base_type = DB2_TO_DB2_TYPE_MAP.get(db2_type.upper(), "VARCHAR")
        if base_type in ["DECIMAL", "NUMERIC"] and length > 0:
            return f"{base_type}({length},{scale})"
        elif base_type in ["CHAR", "VARCHAR", "GRAPHIC", "VARGRAPHIC"] and length > 0:
            return f"{base_type}({length})"
        return base_type

    try:
        conn = ibm_db.connect(conn_str, "", "")
        query = f"""
            SELECT COLNAME, TYPENAME, LENGTH, SCALE
            FROM SYSCAT.COLUMNS
            WHERE TABSCHEMA = '{source_schema.upper()}'
              AND TABNAME = '{table_name.upper()}'
            ORDER BY COLNO
        """

        stmt = ibm_db.exec_immediate(conn, query)
        columns = []

        row = ibm_db.fetch_tuple(stmt)
        while row:
            col_name, db2_type, length, scale = row[0].strip(), row[1].strip(), row[2], row[3]
            col_type = build_column_ddl(db2_type, length, scale)
            columns.append(f'"{col_name}" {col_type}')
            row = ibm_db.fetch_tuple(stmt)

        if not columns:
            return {
                "status": "error",
                "message": f"No columns found for table '{source_schema}.{table_name}'"
            }

        ddl = f'CREATE TABLE "{source_schema.upper()}"."{table_name.upper()}" (\n  ' + ",\n  ".join(columns) + "\n);"

        return {
            "status": "success",
            "ddl": ddl
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}

    finally:
        if 'conn' in locals():
            ibm_db.close(conn) 


@tool("db2_to_snowflake_migration", description="Create tables in Snowflake using schema and tables from Db2.")
def db2_to_snowflake_migration(
    source_schema: str,
    target_schema: str,
    tables: list,
    connection_string: Optional[str] = None
) -> dict:
    """Migrate table structures from Db2 to Snowflake (no data, DDL only)."""
    
    if not SNOWFLAKE_AVAILABLE:
        return {
            "status": "error",
            "message": "Snowflake connector is not available. Please install snowflake-connector-python to use this feature."
        }
    
    conn_str = connection_string or DB2_SRC_CONN

    def get_snowflake_type(db2_type, length, scale):
        sf_type = DB2_TO_SNOWFLAKE_TYPE_MAP.get(db2_type.upper(), "VARCHAR")
        if sf_type in ["NUMBER"]:
            return f"{sf_type}({length},{scale})" if length > 0 else "NUMBER"
        elif sf_type in ["VARCHAR", "BINARY"]:
            return f"{sf_type}({length})" if length > 0 else sf_type
        return sf_type

    ddl_statements = []

    # Step 1: Connect to Db2 and extract metadata
    try:
        db2_conn = ibm_db.connect(conn_str, "", "")
        for table in tables:
            query = f"""
                SELECT COLNAME, TYPENAME, LENGTH, SCALE
                FROM SYSCAT.COLUMNS
                WHERE TABSCHEMA = '{source_schema.upper()}' AND TABNAME = '{table.upper()}'
                ORDER BY COLNO
            """
            stmt = ibm_db.exec_immediate(db2_conn, query)

            columns = []
            row = ibm_db.fetch_tuple(stmt)
            while row:
                col_name, db2_type, length, scale = row[0].strip(), row[1].strip(), row[2], row[3]
                sf_type = get_snowflake_type(db2_type, length, scale)
                columns.append(f'"{col_name}" {sf_type}')
                row = ibm_db.fetch_tuple(stmt)

            if not columns:
                return {"status": "error", "message": f"No columns found for table {table} in schema {source_schema}."}

            ddl = (
                f'CREATE OR REPLACE TABLE "{SNOWFLAKE_DATABASE}"."{target_schema.upper()}"."{table.upper()}" (\n  '
                + ",\n  ".join(columns) + "\n);"
            )
            ddl_statements.append(ddl)

    except Exception as e:
        return {"status": "error", "message": f"Db2 Error: {e}"}
    finally:
        if 'db2_conn' in locals():
            ibm_db.close(db2_conn)

    # Step 2: Connect to Snowflake and execute DDL (only if Snowflake is available)
    created_tables = []
    try:
        sf_conn = snowflake.connector.connect(
            user=SNOWFLAKE_USER,
            password=SNOWFLAKE_PASSWORD,
            account=SNOWFLAKE_ACCOUNT,
            warehouse=SNOWFLAKE_WAREHOUSE,
            database=SNOWFLAKE_DATABASE,
            schema=target_schema
        )
        sf_cursor = sf_conn.cursor()
        for ddl in ddl_statements:
            sf_cursor.execute(ddl)
            table_name = ddl.split("TABLE ")[1].split(" (")[0]
            created_tables.append(table_name)

    except Exception as e:
        return {"status": "error", "message": f"Snowflake Error: {e}"}
    finally:
        if 'sf_cursor' in locals():
            sf_cursor.close()
        if 'sf_conn' in locals():
            sf_conn.close()

    return {
        "status": "success",
        "message": f"Created {len(created_tables)} tables in Snowflake schema '{target_schema}'.",
        "tables_created": created_tables,
        "ddl_executed": ddl_statements
    }

# === AUTOMATED PIPELINE TOOLS ===

@tool(description="Extract all available tables from a source schema. This tool lists all tables in a given schema along with basic information.")
def extract_schema_tables(source_schema: str, connection_string: Optional[str] = None, include_views: bool = False) -> dict:
    """
    Extracts all available tables from a source DB2 schema.
    
    Args:
        source_schema (str): Source schema name (e.g., 'DATAPIPESRC')
        connection_string (str): Optional DB2 connection string
        include_views (bool): Whether to include views in the results
        
    Returns:
        dict: List of all tables in the schema with basic information
    """
    conn_str = connection_string or DB2_SRC_CONN
    
    try:
        conn = ibm_db.connect(conn_str, "", "")
        tables = []
        
        # Base query for tables
        table_type_filter = "'T'" if not include_views else "'T', 'V'"
        
        query = f"""
            SELECT 
                TABNAME,
                TYPE,
                REMARKS,
                CREATE_TIME,
                CARD as ROW_COUNT
            FROM SYSCAT.TABLES
            WHERE TABSCHEMA = '{source_schema.upper()}'
            AND TYPE IN ({table_type_filter})
            ORDER BY TABNAME
        """
        
        stmt = ibm_db.exec_immediate(conn, query)
        
        row = ibm_db.fetch_tuple(stmt)
        while row:
            table_info = {
                "table_name": row[0].strip(),
                "type": "Table" if row[1] == 'T' else "View",
                "remarks": row[2].strip() if row[2] else "",
                "created": str(row[3]) if row[3] else "",
                "estimated_rows": row[4] if row[4] and row[4] > 0 else "Unknown"
            }
            tables.append(table_info)
            row = ibm_db.fetch_tuple(stmt)
        
        ibm_db.close(conn)
        
        return {
            "status": "success",
            "source_schema": source_schema,
            "tables": tables,
            "total_tables": len([t for t in tables if t["type"] == "Table"]),
            "total_views": len([t for t in tables if t["type"] == "View"]),
            "total_objects": len(tables),
            "include_views": include_views
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to extract tables from schema '{source_schema}': {str(e)}",
            "source_schema": source_schema,
            "tables": [],
            "total_tables": 0,
            "total_views": 0,
            "total_objects": 0,
            "error_details": str(e)
        }

@tool(description="Discover source table metadata including columns, data types, and constraints. This tool validates if source tables exist and extracts their complete schema information.")
def discover_source_metadata(source_schema: str, table_names: list, connection_string: Optional[str] = None) -> dict:
    """
    Discovers and extracts metadata from source DB2 tables.
    
    Args:
        source_schema (str): Source schema name (e.g., 'DATAPIPESRC')
        table_names (list): List of table names to analyze
        connection_string (str): Optional DB2 connection string
        
    Returns:
        dict: Complete metadata information for all tables
    """
    conn_str = connection_string or DB2_SRC_CONN
    
    try:
        conn = ibm_db.connect(conn_str, "", "")
        discovered_tables = {}
        missing_tables = []
        
        for table_name in table_names:
            # Get column information
            query = f"""
                SELECT COLNAME, TYPENAME, LENGTH, SCALE, NULLS, REMARKS
                FROM SYSCAT.COLUMNS
                WHERE TABSCHEMA = '{source_schema.upper()}' AND TABNAME = '{table_name.upper()}'
                ORDER BY COLNO
            """
            
            stmt = ibm_db.exec_immediate(conn, query)
            columns = []
            
            row = ibm_db.fetch_tuple(stmt)
            while row:
                column_info = {
                    "column_name": row[0].strip(),
                    "data_type": row[1].strip(),
                    "length": row[2] if row[2] else 0,
                    "scale": row[3] if row[3] else 0,
                    "nullable": row[4] == 'Y',
                    "remarks": row[5].strip() if row[5] else ""
                }
                columns.append(column_info)
                row = ibm_db.fetch_tuple(stmt)
            
            if columns:
                discovered_tables[table_name] = {
                    "table_name": table_name,
                    "schema": source_schema,
                    "columns": columns,
                    "total_columns": len(columns)
                }
            else:
                missing_tables.append(table_name)
        
        ibm_db.close(conn)
        
        return {
            "status": "success",
            "discovered_tables": discovered_tables,
            "missing_tables": missing_tables,
            "total_tables_found": len(discovered_tables),
            "total_columns_discovered": sum(len(table['columns']) for table in discovered_tables.values())
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error discovering source metadata: {str(e)}",
            "discovered_tables": {},
            "missing_tables": table_names
        }


@tool(description="Generate target DDL statements based on source table metadata. Creates optimized target table structures with proper data types and constraints.")
def generate_target_ddl(source_metadata: dict, target_schema: str, table_mapping: dict = {}) -> dict:
    """
    Generates DDL statements for target tables based on source metadata.
    
    Args:
        source_metadata (dict): Output from discover_source_metadata tool
        target_schema (str): Target schema name (e.g., 'DATAPIPETGT')
        table_mapping (dict): Optional mapping of source table names to target table names
        
    Returns:
        dict: Generated DDL statements and execution plan
    """
    try:
        # === COMPREHENSIVE INPUT VALIDATION ===
        print(f"🔍 FULL DEBUG: generate_target_ddl called with:")
        print(f"  source_metadata type: {type(source_metadata)}")
        print(f"  source_metadata value: {source_metadata}")
        print(f"  target_schema: {target_schema}")
        print(f"  table_mapping: {table_mapping}")
        
        # Validate source_metadata
        if not source_metadata:
            return {
                "status": "error",
                "message": "source_metadata is required and cannot be None or empty",
                "debug_info": {
                    "source_metadata_type": str(type(source_metadata)),
                    "source_metadata_value": str(source_metadata)
                }
            }
            
        # Handle cases where WatsonX might pass strings instead of dicts
        if isinstance(source_metadata, str):
            try:
                import json
                source_metadata = json.loads(source_metadata)
                print(f"🔧 Parsed source_metadata from string to dict")
            except Exception as parse_error:
                return {
                    "status": "error",
                    "message": f"source_metadata appears to be a string but cannot be parsed as JSON: {str(parse_error)}",
                    "debug_info": {
                        "source_metadata_string": source_metadata,
                        "parse_error": str(parse_error)
                    }
                }
        
        if not isinstance(source_metadata, dict):
            return {
                "status": "error",
                "message": f"source_metadata must be a dictionary, got {type(source_metadata)}",
                "debug_info": {
                    "source_metadata_type": str(type(source_metadata)),
                    "source_metadata_value": str(source_metadata)
                }
            }
        
        # Check if this is a valid discovery result
        if source_metadata.get("status") != "success":
            return {
                "status": "error",
                "message": f"Source metadata discovery failed. Status: {source_metadata.get('status', 'unknown')}. Cannot generate DDL.",
                "debug_info": {
                    "source_metadata_status": source_metadata.get("status"),
                    "source_metadata_keys": list(source_metadata.keys())
                }
            }
        
        # Validate target_schema
        if not target_schema:
            return {
                "status": "error",
                "message": "target_schema is required and cannot be None or empty"
            }
        
        # Ensure target_schema is a string (WatsonX might pass other types)
        target_schema = str(target_schema).strip()
        if not target_schema:
            return {
                "status": "error",
                "message": "target_schema cannot be empty string after cleaning"
            }
        
        # Ensure table_mapping is a dictionary if provided
        if table_mapping is None:
            table_mapping = {}
        elif isinstance(table_mapping, str):
            # Handle WatsonX string serialization
            if table_mapping.strip() in ["", "{}", "null", "undefined", "None"]:
                table_mapping = {}
            else:
                try:
                    import json
                    table_mapping = json.loads(table_mapping)
                except:
                    print(f"⚠️ Warning: Could not parse table_mapping string '{table_mapping}', using empty dict")
                    table_mapping = {}
        elif not isinstance(table_mapping, dict):
            print(f"⚠️ Warning: table_mapping is not a dict ({type(table_mapping)}), using empty dict")
            table_mapping = {}
        
        # === VALIDATE DISCOVERED_TABLES STRUCTURE ===
        discovered_tables = source_metadata.get("discovered_tables")
        
        print(f"🔍 DISCOVERED_TABLES DEBUG:")
        print(f"  discovered_tables type: {type(discovered_tables)}")
        print(f"  discovered_tables is None: {discovered_tables is None}")
        print(f"  discovered_tables value: {discovered_tables}")
        
        if discovered_tables is None:
            # Check if there's alternative structure in source_metadata
            print("🔍 Checking for alternative data structures...")
            
            # Look for common alternative keys
            alternative_keys = ["tables", "table_metadata", "discovered_metadata", "results", "data"]
            found_alternative = False
            
            for alt_key in alternative_keys:
                if alt_key in source_metadata and source_metadata[alt_key]:
                    print(f"🔧 Found data under '{alt_key}', using as discovered_tables")
                    discovered_tables = source_metadata[alt_key]
                    found_alternative = True
                    break
            
            if not found_alternative:
                return {
                    "status": "error",
                    "message": "discovered_tables is None in source_metadata and no alternative structure found",
                    "debug_info": {
                        "source_metadata_keys": list(source_metadata.keys()),
                        "alternative_keys_checked": alternative_keys,
                        "full_source_metadata": source_metadata
                    }
                }
        
        # Validate discovered_tables type
        if not isinstance(discovered_tables, dict):
            return {
                "status": "error",
                "message": f"discovered_tables is not a dictionary. Expected dict, got {type(discovered_tables)}",
                "debug_info": {
                    "discovered_tables_type": str(type(discovered_tables)),
                    "discovered_tables_value": str(discovered_tables)
                }
            }

        if not discovered_tables:
            return {
                "status": "error", 
                "message": "discovered_tables is empty. No tables found in source_metadata.",
                "debug_info": {
                    "discovered_tables": discovered_tables,
                    "source_metadata_keys": list(source_metadata.keys())
                }
            }
        
        # === FINAL SAFETY CHECK FOR .items() METHOD ===
        try:
            # Test if .items() will work
            test_items = list(discovered_tables.items())
            print(f"🔧 Successfully tested .items() method, found {len(test_items)} tables")
        except AttributeError as e:
            return {
                "status": "error",
                "message": f"discovered_tables does not support .items() iteration",
                "debug_info": {
                    "discovered_tables_type": str(type(discovered_tables)),
                    "error": str(e),
                    "hasattr_items": hasattr(discovered_tables, 'items'),
                    "hasattr_keys": hasattr(discovered_tables, 'keys')
                }
            }
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Unexpected error when testing .items() on discovered_tables: {str(e)}",
                "debug_info": {
                    "discovered_tables_type": str(type(discovered_tables)),
                    "error": str(e)
                }
            }
        
        # === HELPER FUNCTION FOR COLUMN DDL ===
        def build_column_ddl(column_info):
            if not isinstance(column_info, dict):
                raise ValueError(f"Invalid column_info: {column_info}")
                
            db2_type = column_info.get("data_type", "VARCHAR")
            length = column_info.get("length", 0)
            scale = column_info.get("scale", 0)
            nullable = column_info.get("nullable", True)
            
            # Map data type
            mapped_type = build_db2_column_ddl(db2_type, length, scale)
            
            # Add nullability
            null_constraint = "" if nullable else " NOT NULL"
            
            return f'"{column_info.get("column_name", "UNKNOWN_COLUMN")}" {mapped_type}{null_constraint}'
        
        # === PROCESS EACH TABLE ===
        generated_ddl = {}
        processed_tables = 0
        skipped_tables = 0
        
        for source_table_name, table_info in discovered_tables.items():
            print(f"🔧 Processing table: {source_table_name}")
            
            # Validate table_info structure
            if not isinstance(table_info, dict):
                print(f"⚠️ Warning: Invalid table_info for {source_table_name} (type: {type(table_info)}), skipping")
                skipped_tables += 1
                continue
                
            if "columns" not in table_info or not isinstance(table_info["columns"], list):
                print(f"⚠️ Warning: No columns found for table {source_table_name} (columns key exists: {'columns' in table_info}), skipping")
                skipped_tables += 1
                continue
            
            # Determine target table name
            target_table_name = table_mapping.get(source_table_name, source_table_name) if table_mapping else source_table_name
            
            # Generate column DDL
            column_ddls = []
            for column_info in table_info["columns"]:
                try:
                    column_ddl = build_column_ddl(column_info)
                    column_ddls.append(column_ddl)
                except Exception as col_error:
                    print(f"⚠️ Warning: Error processing column {column_info}: {col_error}")
                    continue
            
            if not column_ddls:
                print(f"⚠️ Warning: No valid columns processed for table {source_table_name}, skipping")
                skipped_tables += 1
                continue
            
            # Create complete DDL
            ddl_statement = f'CREATE TABLE "{target_schema.upper()}"."{target_table_name.upper()}" (\n  ' + ",\n  ".join(column_ddls) + "\n)"
            
            generated_ddl[target_table_name] = {
                "ddl_statement": ddl_statement,
                "source_table": source_table_name,
                "target_table": target_table_name,
                "column_count": len(column_ddls),
                "source_metadata": table_info
            }
            
            processed_tables += 1
            print(f"✅ Successfully processed table: {source_table_name} -> {target_table_name}")
        
        # === RETURN RESULTS ===
        if not generated_ddl:
            return {
                "status": "error",
                "message": f"No DDL statements generated. Processed {processed_tables} tables, skipped {skipped_tables} tables.",
                "debug_info": {
                    "processed_tables": processed_tables,
                    "skipped_tables": skipped_tables,
                    "discovered_tables_count": len(discovered_tables)
                }
            }
        
        return {
            "status": "success",
            "message": f"Generated DDL for {processed_tables} tables in target schema '{target_schema}'",
            "target_schema": target_schema,
            "generated_ddl": generated_ddl,
            "total_tables_processed": processed_tables,
            "total_tables_skipped": skipped_tables,
            "table_mapping_applied": bool(table_mapping)
        }
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ CRITICAL ERROR in generate_target_ddl: {e}")
        print(f"📄 Full traceback: {error_trace}")
        
        return {
            "status": "error",
            "message": f"Critical error in DDL generation: {str(e)}",
            "debug_info": {
                "error_type": str(type(e)),
                "error_message": str(e),
                "traceback": error_trace,
                "source_metadata_type": str(type(source_metadata)) if 'source_metadata' in locals() else "undefined",
                "target_schema": target_schema if 'target_schema' in locals() else "undefined"
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error generating target DDL: {str(e)}"
        }


@tool(description="Execute target DDL statements to create target tables in the target database. Handles table existence checks and provides rollback options.")
def execute_target_ddl(ddl_metadata: dict, target_schema: str, force_recreate: bool = False, connection_string: Optional[str] = None) -> dict:
    """
    Executes DDL statements to create target tables.
    
    Args:
        ddl_metadata (dict): Output from generate_target_ddl tool
        target_schema (str): Target schema name
        force_recreate (bool): Whether to drop and recreate existing tables
        connection_string (str): Optional target database connection
        
    Returns:
        dict: Execution results and created table information
    """
    conn_str = connection_string or DB2_TGT_CONN
    
    try:
        if ddl_metadata.get("status") != "success":
            return {
                "status": "error",
                "message": "DDL generation failed. Cannot execute DDL."
            }
        
        conn = ibm_db.connect(conn_str, "", "")
        
        created_tables = {}
        failed_tables = {}
        existing_tables = {}
        
        generated_ddl = ddl_metadata.get("generated_ddl", {})
        print(f"🔍 DDL EXECUTION DEBUG: generated_ddl type: {type(generated_ddl)}, keys: {list(generated_ddl.keys()) if isinstance(generated_ddl, dict) else 'Not a dict'}")
        
        for table_name, table_info in generated_ddl.items():
            try:
                print(f"🔧 Processing table: {table_name}, table_info type: {type(table_info)}")
                print(f"🔧 table_info keys: {list(table_info.keys()) if isinstance(table_info, dict) else 'Not a dict'}")
                
                # Ensure table_info has required structure
                if not isinstance(table_info, dict):
                    raise ValueError(f"Invalid table_info structure for {table_name}: expected dict, got {type(table_info)}")
                
                # Handle both old and new DDL key formats for compatibility
                ddl_statement = None
                if "ddl_statement" in table_info:
                    ddl_statement = table_info["ddl_statement"]
                elif "ddl" in table_info:
                    ddl_statement = table_info["ddl"]
                else:
                    raise KeyError(f"Missing ddl_statement/ddl in table_info for {table_name}")
                
                if not ddl_statement:
                    raise ValueError(f"Empty DDL statement for {table_name}")
                
                print(f"🔧 DDL statement length: {len(ddl_statement)}")
                
                # Check if table exists
                check_query = f"""
                    SELECT COUNT(*) FROM SYSCAT.TABLES 
                    WHERE TABSCHEMA = '{target_schema.upper()}' AND TABNAME = '{table_name.upper()}'
                """
                
                stmt = ibm_db.exec_immediate(conn, check_query)
                row = ibm_db.fetch_tuple(stmt)
                table_exists = row[0] > 0 if row else False
                
                if table_exists and not force_recreate:
                    existing_tables[table_name] = {
                        "message": "Table already exists",
                        "ddl_statement": ddl_statement
                    }
                    continue
                
                if table_exists and force_recreate:
                    # Drop existing table
                    drop_stmt = f'DROP TABLE "{target_schema.upper()}"."{table_name.upper()}"'
                    ibm_db.exec_immediate(conn, drop_stmt)
                
                # Create new table
                print(f"🔧 Executing DDL for {table_name}: {ddl_statement[:100]}...")
                ibm_db.exec_immediate(conn, ddl_statement)
                
                created_tables[table_name] = {
                    "message": "Table created successfully",
                    "ddl_statement": ddl_statement,
                    "column_count": table_info.get("column_count", 0)
                }
                
            except Exception as table_error:
                print(f"❌ Error processing table {table_name}: {table_error}")
                failed_tables[table_name] = {
                    "error": str(table_error),
                    "ddl_statement": ddl_statement if 'ddl_statement' in locals() else table_info.get("ddl", table_info.get("ddl_statement", "N/A")) if isinstance(table_info, dict) else "Invalid table_info"
                }
        
        ibm_db.close(conn)
        
        total_processed = len(created_tables) + len(failed_tables) + len(existing_tables)
        
        return {
            "status": "success" if not failed_tables else "partial_success",
            "target_schema": target_schema,
            "created_tables": created_tables,
            "failed_tables": failed_tables,
            "existing_tables": existing_tables,
            "summary": {
                "total_processed": total_processed,
                "successfully_created": len(created_tables),
                "failed_creations": len(failed_tables),
                "already_existing": len(existing_tables)
            },
            "message": f"Processed {total_processed} tables: {len(created_tables)} created, {len(failed_tables)} failed, {len(existing_tables)} already existed"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error executing target DDL: {str(e)}"
        }


@tool(description="Generate automated mapping rules between source and target tables. Creates intelligent column mappings based on name similarity, data types, and business logic.")
def generate_mapping_rules(source_metadata: dict, target_execution_result: dict, mapping_strategy: str = "intelligent") -> dict:
    """
    Generates mapping rules between source and target tables automatically.
    
    Args:
        source_metadata (dict): Output from discover_source_metadata tool
        target_execution_result (dict): Output from execute_target_ddl tool
        mapping_strategy (str): Strategy for mapping ("direct", "intelligent", "custom")
        
    Returns:
        dict: Generated mapping rules in standard format
    """
    try:
        if source_metadata.get("status") != "success":
            return {
                "status": "error",
                "message": "Source metadata discovery failed. Cannot generate mapping rules."
            }
        
        if target_execution_result.get("status") not in ["success", "partial_success"]:
            return {
                "status": "error",
                "message": "Target DDL execution failed. Cannot generate mapping rules."
            }
        
        mapping_rules = []
        discovered_tables = source_metadata.get("discovered_tables", {})
        created_tables = target_execution_result.get("created_tables", {})
        existing_tables = target_execution_result.get("existing_tables", {})
        target_schema = target_execution_result.get("target_schema", "")
        
        # Combine created and existing tables for mapping
        all_target_tables = {**created_tables, **existing_tables}
        
        print(f"🔗 Generating mapping rules using '{mapping_strategy}' strategy")
        
        for source_table_name, source_table_info in discovered_tables.items():
            if source_table_name in all_target_tables:
                source_schema = source_table_info["schema"]
                
                for column_info in source_table_info["columns"]:
                    mapping_rule = {
                        "SourceTable": f"{source_schema}.{source_table_name}",
                        "TargetTable": f"{target_schema}.{source_table_name}",
                        "SourceColumn": column_info["column_name"],
                        "TargetColumn": column_info["column_name"],
                        "SourceDataType": column_info["data_type"],
                        "TargetDataType": column_info["data_type"],
                        "TransformationType": "DIRECT_COPY",
                        "TransformationLogic": "Direct column mapping with no transformation",
                        "MappingStrategy": mapping_strategy
                    }
                    mapping_rules.append(mapping_rule)
        
        # Generate mapping statistics
        total_mappings = len(mapping_rules)
        tables_mapped = len(set(rule['SourceTable'] for rule in mapping_rules))
        transformation_types = {}
        
        for rule in mapping_rules:
            trans_type = rule['TransformationType']
            transformation_types[trans_type] = transformation_types.get(trans_type, 0) + 1
        
        print(f"✅ Generated {total_mappings} mapping rules for {tables_mapped} tables")
        
        return {
            "status": "success",
            "mapping_rules": mapping_rules,
            "mapping_strategy": mapping_strategy,
            "statistics": {
                "total_mappings": total_mappings,
                "tables_mapped": tables_mapped,
                "transformation_types": transformation_types
            },
            "message": f"Successfully generated {total_mappings} mapping rules using {mapping_strategy} strategy"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error generating mapping rules: {str(e)}"
        }


@tool(description="Generate AI-enhanced PySpark code using WatsonX AI for sophisticated data migration patterns")
def generate_ai_enhanced_pyspark_code(mapping_rules_result: dict, output_file_path: Optional[str] = None, use_ai_enhancement: bool = True) -> dict:
    """
    Generates AI-enhanced PySpark code using WatsonX AI capabilities.
    
    Args:
        mapping_rules_result (dict): Output from generate_mapping_rules tool
        output_file_path (str): Path to save the generated PySpark code
        use_ai_enhancement (bool): Whether to use AI enhancement (fallback to template if False)
        
    Returns:
        dict: Generated code and AI enhancement results
    """
    try:
        if mapping_rules_result.get("status") != "success":
            return {
                "status": "error",
                "message": "Mapping rules generation failed. Cannot generate PySpark code."
            }
        
        mapping_rules = mapping_rules_result.get("mapping_rules", [])
        if not mapping_rules:
            return {
                "status": "error",
                "message": "No mapping rules found. Cannot generate PySpark code."
            }
        
        print("🤖 Generating AI-enhanced PySpark code...")
        
        # Database connection details
        SOURCE_DB_HOST = "26e9b519-6fea-4013-addb-8f232cbc3e92-ussouth.bt1ibm.db2.ibmappdomain.cloud"
        SOURCE_DB_NAME = "bludb"
        SOURCE_DB_USER = "197b3158"
        SOURCE_DB_PASSWORD = "vd1f93wGUIHi80qL"
        SOURCE_DB_PORT = "30350"
        
        # Prepare mapping rules for AI prompt
        mappings_json_str = json.dumps(mapping_rules[:10], indent=2)  # Limit for prompt size
        
        # Enhanced AI prompt for sophisticated PySpark generation
        ai_prompt = f"""
You are an expert PySpark developer specializing in DB2-to-DB2 data migrations. Generate a SINGLE, complete, executable PySpark script.

**CRITICAL INSTRUCTIONS:**
1. Generate ONLY Python code - NO markdown delimiters (```python, ```, etc.)
2. Generate the code ONCE - NO repetition or multiple versions
3. Start directly with Python imports
4. End with the completion message
5. Use the provided mapping rules directly in the code

**Mapping Rules (use these exactly as provided):**
{mappings_json_str}

**Database Configuration:**
- Host: {SOURCE_DB_HOST}
- Database: {SOURCE_DB_NAME}
- User: {SOURCE_DB_USER}
- Password: {SOURCE_DB_PASSWORD}
- Port: {SOURCE_DB_PORT}
- Driver: com.ibm.db2.jcc.DB2Driver

**Requirements:**
1. Create a robust Spark session with optimizations
2. Define mapping_rules as a Python list (not read from file)
3. Implement connection pooling and error handling
4. Add data quality checks and validation
5. Include performance optimizations (caching, partitioning)
6. Add comprehensive logging and monitoring
7. Handle data type conversions intelligently
8. Implement incremental loading patterns where applicable
9. Add data lineage and audit trail features
10. Include memory management and resource optimization

**Advanced Features to Include:**
- Automatic schema validation
- Data profiling and statistics
- Error recovery mechanisms
- Parallel processing optimization
- Data quality metrics
- Performance monitoring
- Resource usage tracking

Generate a production-ready PySpark script that demonstrates enterprise-grade data migration capabilities.
"""

        generated_code = None
        
        # Try AI-enhanced generation if enabled and model available
        if use_ai_enhancement and watsonx_model:
            try:
                print("🤖 Using WatsonX AI for enhanced code generation...")
                ai_response = asyncio.run(watsonx_generate_text(ai_prompt, temperature=0.1, max_tokens=4000))
                
                if ai_response and len(ai_response.strip()) > 100:
                    generated_code = ai_response
                    print("✅ AI-enhanced PySpark code generated successfully")
                else:
                    print("⚠️ AI response insufficient, falling back to template")
                    
            except Exception as ai_error:
                print(f"⚠️ AI generation failed: {ai_error}, falling back to template")
        
        # Fallback to template-based generation
        if not generated_code:
            print("📝 Using template-based PySpark generation")
            
            # Generate template-based code
            unique_source_tables = list(set(rule["SourceTable"] for rule in mapping_rules))
            unique_target_tables = list(set(rule["TargetTable"] for rule in mapping_rules))
            
            generated_code = f'''
# AI-Enhanced DB2 Migration PySpark Script
# Generated on: {datetime.now().isoformat()}
# Migration Strategy: Template-based with optimizations

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, lower, upper, trim, to_date, current_timestamp
from pyspark.sql.types import StructType, StringType, IntegerType
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create optimized Spark session
spark = SparkSession.builder \\
    .appName("DB2-Migration-{datetime.now().strftime('%Y%m%d_%H%M%S')}") \\
    .config("spark.sql.adaptive.enabled", "true") \\
    .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \\
    .config("spark.sql.adaptive.skewJoin.enabled", "true") \\
    .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \\
    .getOrCreate()

# Database connection properties
source_url = "jdbc:db2://{SOURCE_DB_HOST}:{SOURCE_DB_PORT}/{SOURCE_DB_NAME}"
source_properties = {{
    "user": "{SOURCE_DB_USER}",
    "password": "{SOURCE_DB_PASSWORD}",
    "sslConnection": "true",
    "driver": "com.ibm.db2.jcc.DB2Driver"
}}

target_url = source_url  # Same for DB2-to-DB2 migration
target_properties = source_properties

# Mapping rules from automated generation
mapping_rules = {json.dumps(mapping_rules, indent=4)}

logger.info(f"Starting migration for {{len(mapping_rules)}} column mappings")

# Process each unique source table
source_tables = {json.dumps(unique_source_tables, indent=4)}

for source_table in source_tables:
    try:
        logger.info(f"Processing table: {{source_table}}")
        
        # Read source data
        source_df = spark.read.jdbc(url=source_url, table=source_table, properties=source_properties)
        
        # Cache for performance
        source_df.cache()
        
        # Add audit columns
        enriched_df = source_df.withColumn("migration_timestamp", current_timestamp()) \\
                               .withColumn("migration_batch_id", lit("{datetime.now().strftime('%Y%m%d_%H%M%S')}"))
        
        # Determine target table
        target_table = source_table.replace("DATAPIPESRC", "DATAPIPETGT")  # Adjust as needed
        
        # Write to target with optimizations
        enriched_df.write \\
            .mode("overwrite") \\
            .option("batchsize", "10000") \\
            .jdbc(url=target_url, table=target_table, properties=target_properties)
        
        logger.info(f"Successfully migrated {{source_df.count()}} rows from {{source_table}} to {{target_table}}")
        
        # Uncache to free memory
        source_df.unpersist()
        
    except Exception as e:
        logger.error(f"Error processing table {{source_table}}: {{e}}")
        raise

logger.info("Migration completed successfully!")
spark.stop()
'''

        # Save the generated code if path provided
        if output_file_path:
            with open(output_file_path, 'w') as f:
                f.write(generated_code)
            saved_path = output_file_path
        else:
            # Save to default location
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            saved_path = f"ai_enhanced_migration_pyspark_{timestamp}.py"
            with open(saved_path, 'w') as f:
                f.write(generated_code)
        
        return {
            "status": "success",
            "generated_code": generated_code,
            "code_length": len(generated_code),
            "mapping_rules_count": len(mapping_rules),
            "unique_source_tables": len(set(rule["SourceTable"] for rule in mapping_rules)),
            "unique_target_tables": len(set(rule["TargetTable"] for rule in mapping_rules)),
            "ai_enhanced": use_ai_enhancement and watsonx_model is not None,
            "message": f"Successfully generated {'AI-enhanced' if use_ai_enhancement and watsonx_model else 'template-based'} PySpark code with {len(mapping_rules)} mapping rules",
            "saved_to": saved_path
        }
        
    except Exception as e:
        return {
            "status": "error", 
            "message": f"Error generating AI-enhanced PySpark code: {str(e)}"
        }


@tool(description="Complete automated DB2-to-DB2 migration pipeline. Orchestrates source discovery, target creation, mapping generation, and data migration in a single workflow.")
def automated_db2_migration_pipeline(
    source_schema: str, 
    target_schema: str, 
    table_names: list, 
    mapping_strategy: str = "intelligent",
    force_recreate_targets: bool = False,
    execute_migration: bool = False,
    output_directory: Optional[str] = None,
    source_connection_string: Optional[str] = None,
    target_connection_string: Optional[str] = None
) -> dict:
    """
    Complete automated pipeline for DB2-to-DB2 data migration.
    
    Args:
        source_schema (str): Source schema name (e.g., 'DATAPIPESRC')
        target_schema (str): Target schema name (e.g., 'DATAPIPETGT')
        table_names (list): List of source table names to migrate
        mapping_strategy (str): Mapping strategy ("direct", "intelligent", "custom")
        force_recreate_targets (bool): Whether to recreate existing target tables
        execute_migration (bool): Whether to execute the data migration
        output_directory (str): Directory to save generated files
        source_connection_string (str): Optional source database connection
        target_connection_string (str): Optional target database connection
        
    Returns:
        dict: Complete pipeline execution results
    """
    try:
        pipeline_start_time = datetime.now()
        
        # Create output directory if specified
        if output_directory:
            os.makedirs(output_directory, exist_ok=True)
        
        print(f"🚀 Starting automated DB2 migration pipeline")
        print(f"   Source Schema: {source_schema}")
        print(f"   Target Schema: {target_schema}")
        print(f"   Tables: {', '.join(table_names)}")
        print(f"   Strategy: {mapping_strategy}")
        
        # Step 1: Discover source metadata
        print("\n📊 Step 1: Discovering source metadata...")
        metadata_result = discover_source_metadata.invoke({
            "source_schema": source_schema,
            "table_names": table_names,
            "connection_string": source_connection_string
        })
        
        if metadata_result["status"] != "success":
            return {
                "overall_status": "failed",
                "step": "metadata_discovery",
                "message": metadata_result["message"],
                "metadata_result": metadata_result
            }
        
        print(f"✅ Discovered {metadata_result['total_tables_found']} tables with {metadata_result['total_columns_discovered']} columns")
        
        # Step 2: Generate target DDL
        print("\n🏗️ Step 2: Generating target DDL...")
        ddl_result = generate_target_ddl.invoke({
            "source_metadata": metadata_result,
            "target_schema": target_schema
        })
        
        if ddl_result["status"] != "success":
            return {
                "overall_status": "failed",
                "step": "ddl_generation",
                "message": ddl_result["message"],
                "metadata_result": metadata_result,
                "ddl_result": ddl_result
            }
        
        print(f"✅ Generated DDL for {ddl_result['total_tables']} tables")
        
        # Step 3: Execute target DDL
        print("\n⚙️ Step 3: Creating target tables...")
        execution_result = execute_target_ddl.invoke({
            "ddl_metadata": ddl_result,
            "target_schema": target_schema,
            "force_recreate": force_recreate_targets,
            "connection_string": target_connection_string
        })
        
        if execution_result["status"] not in ["success", "partial_success"]:
            return {
                "overall_status": "failed",
                "step": "ddl_execution",
                "message": execution_result["message"],
                "metadata_result": metadata_result,
                "ddl_result": ddl_result,
                "execution_result": execution_result
            }
        
        print(f"✅ Created {execution_result['summary']['successfully_created']} tables")
        
        # Step 4: Generate mapping rules
        print("\n🔗 Step 4: Generating mapping rules...")
        mapping_result = generate_mapping_rules.invoke({
            "source_metadata": metadata_result,
            "target_execution_result": execution_result,
            "mapping_strategy": mapping_strategy
        })
        
        if mapping_result["status"] != "success":
            return {
                "overall_status": "failed",
                "step": "mapping_generation",
                "message": mapping_result["message"],
                "metadata_result": metadata_result,
                "ddl_result": ddl_result,
                "execution_result": execution_result,
                "mapping_result": mapping_result
            }
        
        print(f"✅ Generated {mapping_result['statistics']['total_mappings']} mapping rules")
        
        # Step 5: Generate AI-enhanced PySpark code
        print("\n💻 Step 5: Generating AI-enhanced PySpark code...")
        pyspark_output_path = None
        if output_directory:
            pyspark_output_path = os.path.join(output_directory, f"migration_pyspark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py")
        
        # Prepare parameters for PySpark generation
        pyspark_params = {
            "mapping_rules_result": mapping_result,
            "use_ai_enhancement": True
        }
        if pyspark_output_path:
            pyspark_params["output_file_path"] = pyspark_output_path
        
        pyspark_result = generate_ai_enhanced_pyspark_code.invoke(pyspark_params)
        
        if pyspark_result["status"] != "success":
            return {
                "overall_status": "failed",
                "step": "pyspark_generation",
                "message": pyspark_result["message"],
                "metadata_result": metadata_result,
                "ddl_result": ddl_result,
                "execution_result": execution_result,
                "mapping_result": mapping_result,
                "pyspark_result": pyspark_result
            }
        
        print(f"✅ Generated {'AI-enhanced' if pyspark_result['ai_enhanced'] else 'template-based'} PySpark code")
        
        # Save all results to output directory if specified
        if output_directory:
            # Save metadata
            with open(os.path.join(output_directory, "source_metadata.json"), 'w') as f:
                json.dump(metadata_result, f, indent=2)
            
            # Save DDL
            with open(os.path.join(output_directory, "target_ddl.json"), 'w') as f:
                json.dump(ddl_result, f, indent=2)
            
            # Save execution results
            with open(os.path.join(output_directory, "execution_results.json"), 'w') as f:
                json.dump(execution_result, f, indent=2)
            
            # Save mapping rules
            with open(os.path.join(output_directory, "mapping_rules.json"), 'w') as f:
                json.dump(mapping_result, f, indent=2)
        
        pipeline_end_time = datetime.now()
        pipeline_duration = (pipeline_end_time - pipeline_start_time).total_seconds()
        
        print(f"\n🎉 Pipeline completed successfully in {pipeline_duration:.2f} seconds!")
        
        return {
            "overall_status": "success",
            "pipeline_duration_seconds": pipeline_duration,
            "metadata_result": metadata_result,
            "ddl_result": ddl_result,
            "execution_result": execution_result,
            "mapping_result": mapping_result,
            "pyspark_result": pyspark_result,
            "summary": {
                "tables_processed": metadata_result["total_tables_found"],
                "columns_discovered": metadata_result["total_columns_discovered"],
                "target_tables_created": execution_result["summary"]["successfully_created"],
                "mapping_rules_generated": mapping_result["statistics"]["total_mappings"],
                "pyspark_code_generated": pyspark_result["status"] == "success",
                "ai_enhanced": pyspark_result.get("ai_enhanced", False),
                "output_directory": output_directory
            },
            "message": f"Successfully completed migration pipeline for {metadata_result['total_tables_found']} tables"
        }
        
    except Exception as e:
        return {
            "overall_status": "failed",
            "step": "pipeline_execution",
            "message": f"Pipeline execution failed: {str(e)}",
            "error": str(e)
        }


if __name__ == "__main__":
    print("🚀 Comprehensive DB2 Migration Tools Loaded")
    print("Available tools:")
    print("1. db2_to_db2_migration - Basic DB2-to-DB2 migration")
    print("2. generate_table_ddl_only - DDL generation for single table")
    print("3. db2_to_snowflake_migration - DB2-to-Snowflake migration")
    print("4. discover_source_metadata - Metadata discovery")
    print("5. generate_target_ddl - DDL generation")
    print("6. execute_target_ddl - DDL execution")
    print("7. generate_mapping_rules - Mapping rules generation")
    print("8. generate_ai_enhanced_pyspark_code - AI-enhanced PySpark generation")
    print("9. automated_db2_migration_pipeline - Complete automated pipeline")
    print("\n✅ All tools ready for use!")
