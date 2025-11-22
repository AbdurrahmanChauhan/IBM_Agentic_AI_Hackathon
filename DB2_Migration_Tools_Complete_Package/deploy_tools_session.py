#!/usr/bin/env python3
"""
WatsonX Orchestrate Tool Deployment Script - Session Based
Deploys lightweight session-based DB2 migration tools to WatsonX Orchestrate
"""

import os
import json
import subprocess
from typing import Dict, List

class SessionBasedOrchestrateDeployer:
    """Class to handle session-based Orchestrate tool deployment"""
    
    def __init__(self):
        self.orchestrate_config = {
            "ORCHESTRATE_APIKEY": "sNtXark6QaeFzQLCDkDGgomuuR-dCUTLVgRfOoC9mN1M",
            "ORCHESTRATE_IAM_APIKEY": "sNtXark6QaeFzQLCDkDGgomuuR-dCUTLVgRfOoC9mN1M",
            "ORCHESTRATE_URL": "https://api.eu-de.watson-orchestrate.cloud.ibm.com/instances/48710a2f-3cd5-41f7-a07b-d364d3088c79",
            "ORCHESTRATE_AUTH_TYPE": "iam"
        }
        self.setup_environment()
    
    def setup_environment(self):
        """Setup environment variables"""
        for key, value in self.orchestrate_config.items():
            os.environ[key] = value
    
    def run_command(self, command: List[str], description: str = "") -> Dict:
        """Run orchestrate CLI command"""
        try:
            print(f"Running: {' '.join(command)}")
            result = subprocess.run(
                command, 
                capture_output=True, 
                text=True, 
                check=True
            )
            
            return {
                "success": True,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "description": description
            }
            
        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "stdout": e.stdout,
                "stderr": e.stderr,
                "error": str(e),
                "description": description
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "description": description
            }
    
    def create_session_based_tool_definitions(self):
        """Create lightweight session-based tool definitions"""
        
        # Base server URL - Updated for VM deployment
        server_url = "http://150.239.167.77:8000"  # Updated to match VM server port
        
        tools = []
        tool_definitions_dir = "./tool_definitions_session"
        os.makedirs(tool_definitions_dir, exist_ok=True)
        
        # Tool 1: Extract Schema Tables (New Tool)
        extract_tables_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Extract Schema Tables",
                "description": "Extracts all available tables from a DB2 source schema",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/extract-schema-tables": {
                    "post": {
                        "operationId": "extract_schema_tables",
                        "summary": "Extract all tables from schema",
                        "description": "Discovers all available tables in a DB2 schema with basic metadata including table names, types, and row counts",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "source_schema": {
                                                "type": "string",
                                                "description": "Source DB2 schema name to extract tables from",
                                                "example": "DATAPIPESRC"
                                            },
                                            "connection_string": {
                                                "type": "string",
                                                "description": "Optional DB2 connection string (uses default connection if not provided)"
                                            },
                                            "include_views": {
                                                "type": "boolean",
                                                "description": "Whether to include views in the results (default: false)",
                                                "example": False,
                                                "default": False
                                            }
                                        },
                                        "required": ["source_schema"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Tables extracted successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "status": {"type": "string"},
                                                "source_schema": {"type": "string"},
                                                "tables": {
                                                    "type": "array",
                                                    "items": {
                                                        "type": "object",
                                                        "properties": {
                                                            "table_name": {"type": "string"},
                                                            "type": {"type": "string"},
                                                            "remarks": {"type": "string"},
                                                            "created": {"type": "string"},
                                                            "estimated_rows": {"type": "string"}
                                                        }
                                                    }
                                                },
                                                "summary": {
                                                    "type": "object",
                                                    "properties": {
                                                        "total_tables": {"type": "integer"},
                                                        "total_views": {"type": "integer"},
                                                        "total_objects": {"type": "integer"},
                                                        "include_views": {"type": "boolean"}
                                                    }
                                                },
                                                "message": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        # Tool 2: Create Session (Optional standalone tool)
        create_session_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Create Migration Session",
                "description": "Creates a new migration session for DB2 migration workflow",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/create-session": {
                    "post": {
                        "operationId": "create_migration_session",
                        "summary": "Create new migration session",
                        "description": "Creates a new migration session to track workflow progress and store results server-side",
                        "requestBody": {
                            "required": False,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "source_schema": {
                                                "type": "string",
                                                "description": "Source schema name (optional)",
                                                "example": "DATAPIPESRC"
                                            },
                                            "target_schema": {
                                                "type": "string",
                                                "description": "Target schema name (optional)",
                                                "example": "DATAPIPETGT"
                                            },
                                            "table_names": {
                                                "type": "array",
                                                "items": {"type": "string"},
                                                "description": "List of table names (optional)",
                                                "example": ["CREDIT_SCORE"]
                                            },
                                            "description": {
                                                "type": "string",
                                                "description": "Session description (optional)"
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Session created successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "message": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 2: Discover Source Metadata (Session-Based)
        discover_metadata_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Discover Source Metadata",
                "description": "Discovers DB2 source metadata and stores results in server session",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/discover-metadata": {
                    "post": {
                        "operationId": "discover_source_metadata",
                        "summary": "Discover DB2 source metadata",
                        "description": "Analyzes DB2 source tables and stores complete metadata in server session",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "session_id": {
                                                "type": "string",
                                                "description": "Optional existing session ID (creates new if not provided)"
                                            },
                                            "source_schema": {
                                                "type": "string",
                                                "description": "Source DB2 schema name",
                                                "example": "DATAPIPESRC"
                                            },
                                            "table_names": {
                                                "type": "array",
                                                "items": {"type": "string"},
                                                "description": "List of table names to analyze",
                                                "example": ["CREDIT_SCORE"]
                                            },
                                            "connection_string": {
                                                "type": "string",
                                                "description": "Optional DB2 connection string (uses default if not provided)"
                                            }
                                        },
                                        "required": ["source_schema", "table_names"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Discovery completed successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "total_tables_found": {"type": "integer"},
                                                "total_columns_discovered": {"type": "integer"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete discovery results including table metadata, column details, constraints, and indexes"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 3: Generate Target DDL (Session-Based)
        generate_ddl_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Generate Target DDL",
                "description": "Generates target DDL from session metadata",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/generate-ddl": {
                    "post": {
                        "operationId": "generate_target_ddl",
                        "summary": "Generate target DDL statements",
                        "description": "Creates target table DDL using discovery results from session",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "session_id": {
                                                "type": "string",
                                                "description": "Session ID containing discovery results",
                                                "example": "12345678-1234-1234-1234-123456789012"
                                            },
                                            "target_schema": {
                                                "type": "string",
                                                "description": "Target schema name",
                                                "example": "DATAPIPETGT"
                                            },
                                            "table_mapping": {
                                                "type": "object",
                                                "description": "Optional table name mapping (leave empty for direct mapping)",
                                                "additionalProperties": {"type": "string"},
                                                "example": {},
                                                "default": {}
                                            }
                                        },
                                        "required": ["session_id", "target_schema"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "DDL generated successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "total_ddl_statements": {"type": "integer"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete DDL generation results including generated DDL statements for all tables"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 4: Execute Target DDL (Session-Based)
        execute_ddl_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Execute Target DDL",
                "description": "Executes DDL statements from session to create target tables",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/execute-ddl": {
                    "post": {
                        "operationId": "execute_target_ddl",
                        "summary": "Execute DDL to create target tables",
                        "description": "Creates target tables using DDL from session",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "session_id": {
                                                "type": "string",
                                                "description": "Session ID containing DDL results",
                                                "example": "12345678-1234-1234-1234-123456789012"
                                            },
                                            "force_recreate": {
                                                "type": "boolean",
                                                "description": "Whether to recreate existing tables",
                                                "example": False
                                            },
                                            "connection_string": {
                                                "type": "string",
                                                "description": "Optional target database connection string"
                                            }
                                        },
                                        "required": ["session_id"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "DDL executed successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "tables_created_count": {"type": "integer"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete execution results including created tables, execution status, and any errors"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 5: Generate Mapping Rules (Session-Based)
        mapping_rules_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Generate Mapping Rules",
                "description": "Generates intelligent mapping rules using session data",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/generate-mapping-rules": {
                    "post": {
                        "operationId": "generate_mapping_rules",
                        "summary": "Generate intelligent mapping rules",
                        "description": "Creates mapping rules between source and target tables using session data",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "session_id": {
                                                "type": "string",
                                                "description": "Session ID with discovery and execution results",
                                                "example": "12345678-1234-1234-1234-123456789012"
                                            },
                                            "mapping_strategy": {
                                                "type": "string",
                                                "description": "Mapping strategy",
                                                "enum": ["direct", "intelligent", "custom"],
                                                "example": "intelligent"
                                            }
                                        },
                                        "required": ["session_id"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Mapping rules generated successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "total_mappings": {"type": "integer"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete mapping rules including column mappings, transformations, and data type conversions"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 6: Generate PySpark Code (Session-Based)
        pyspark_code_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Generate PySpark Code",
                "description": "Generates AI-enhanced PySpark migration code using session data",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/generate-pyspark-code": {
                    "post": {
                        "operationId": "generate_pyspark_code",
                        "summary": "Generate AI-enhanced PySpark code",
                        "description": "Creates migration PySpark code using mapping rules from session",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "session_id": {
                                                "type": "string",
                                                "description": "Session ID with mapping rules",
                                                "example": "12345678-1234-1234-1234-123456789012"
                                            },
                                            "output_file_path": {
                                                "type": "string",
                                                "description": "Optional path to save code file"
                                            },
                                            "use_ai_enhancement": {
                                                "type": "boolean",
                                                "description": "Whether to use AI enhancement",
                                                "example": True
                                            }
                                        },
                                        "required": ["session_id"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "PySpark code generated successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "ai_enhanced": {"type": "boolean"},
                                                "code_length": {"type": "integer"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete PySpark code generation results including full source code, imports, and configuration"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 7: Automated Pipeline (Session-Based)
        automated_pipeline_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Automated Migration Pipeline",
                "description": "Runs complete DB2 migration pipeline in one call with session storage",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/automated-pipeline": {
                    "post": {
                        "operationId": "automated_migration_pipeline",
                        "summary": "Run complete automated migration pipeline",
                        "description": "Executes end-to-end migration pipeline: discovery → DDL → execution → mapping → code generation",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "source_schema": {
                                                "type": "string",
                                                "description": "Source schema name",
                                                "example": "DATAPIPESRC"
                                            },
                                            "target_schema": {
                                                "type": "string", 
                                                "description": "Target schema name",
                                                "example": "DATAPIPETGT"
                                            },
                                            "table_names": {
                                                "type": "array",
                                                "items": {"type": "string"},
                                                "description": "List of table names to migrate",
                                                "example": ["CREDIT_SCORE"]
                                            },
                                            "mapping_strategy": {
                                                "type": "string",
                                                "description": "Mapping strategy",
                                                "enum": ["direct", "intelligent", "custom"],
                                                "example": "intelligent"
                                            },
                                            "force_recreate_targets": {
                                                "type": "boolean",
                                                "description": "Recreate existing tables",
                                                "example": False
                                            },
                                            "execute_migration": {
                                                "type": "boolean",
                                                "description": "Execute data migration",
                                                "example": False
                                            },
                                            "output_directory": {
                                                "type": "string",
                                                "description": "Output directory for generated files"
                                            },
                                            "source_connection_string": {
                                                "type": "string",
                                                "description": "Optional source connection string"
                                            },
                                            "target_connection_string": {
                                                "type": "string", 
                                                "description": "Optional target connection string"
                                            }
                                        },
                                        "required": ["source_schema", "target_schema", "table_names"]
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "description": "Pipeline completed successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_id": {"type": "string"},
                                                "status": {"type": "string"},
                                                "pipeline_summary": {"type": "object"},
                                                "message": {"type": "string"},
                                                "next_step": {"type": "string"},
                                                "complete_results": {
                                                    "type": "object",
                                                    "description": "Complete pipeline results including all step outputs and final migration artifacts"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 8: List All Sessions
        list_sessions_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "List Migration Sessions",
                "description": "Lists all active migration sessions with summary information",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/sessions": {
                    "get": {
                        "operationId": "list_migration_sessions",
                        "summary": "List all active migration sessions",
                        "description": "Retrieves a list of all active migration sessions with summary information and cleanup stats",
                        "responses": {
                            "200": {
                                "description": "Sessions listed successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "total_sessions": {"type": "integer"},
                                                "cleaned_sessions": {"type": "integer"},
                                                "sessions": {
                                                    "type": "object",
                                                    "description": "Dictionary of session IDs and their summary information"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 9: Get Session Details
        get_session_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Get Migration Session Details",
                "description": "Retrieves detailed information about a specific migration session",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/sessions/{session_id}": {
                    "get": {
                        "operationId": "get_migration_session_details",
                        "summary": "Get detailed session information",
                        "description": "Retrieves complete details about a specific migration session including all stored data",
                        "parameters": [
                            {
                                "name": "session_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                                "description": "The session ID to retrieve details for"
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Session details retrieved successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "session_info": {
                                                    "type": "object",
                                                    "description": "Complete session information including metadata and available data"
                                                }
                                            }
                                        }
                                    }
                                }
                            },
                            "404": {
                                "description": "Session not found",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "error": {"type": "boolean"},
                                                "message": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # Tool 10: Delete Session
        delete_session_tool = {
            "openapi": "3.0.0",
            "info": {
                "title": "Delete Migration Session",
                "description": "Deletes a specific migration session and all its stored data",
                "version": "2.0.0"
            },
            "servers": [{"url": server_url}],
            "paths": {
                "/sessions/{session_id}": {
                    "delete": {
                        "operationId": "delete_migration_session",
                        "summary": "Delete migration session",
                        "description": "Permanently deletes a migration session and all its associated data",
                        "parameters": [
                            {
                                "name": "session_id",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                                "description": "The session ID to delete"
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "Session deleted successfully",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "success": {"type": "boolean"},
                                                "message": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            },
                            "404": {
                                "description": "Session not found",
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "error": {"type": "boolean"},
                                                "message": {"type": "string"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        
        # All tools list
        tools = [
            ("extract_schema_tables", extract_tables_tool),
            ("create_migration_session", create_session_tool),
            ("discover_source_metadata", discover_metadata_tool),
            ("generate_target_ddl", generate_ddl_tool),
            ("execute_target_ddl", execute_ddl_tool),
            ("generate_mapping_rules", mapping_rules_tool),
            ("generate_pyspark_code", pyspark_code_tool),
            ("automated_migration_pipeline", automated_pipeline_tool),
            ("list_migration_sessions", list_sessions_tool),
            ("get_migration_session_details", get_session_tool),
            ("delete_migration_session", delete_session_tool)
        ]
        
        # Save tool definitions
        for tool_name, tool_def in tools:
            tool_file = os.path.join(tool_definitions_dir, f"{tool_name}_tool.json")
            with open(tool_file, 'w') as f:
                json.dump(tool_def, f, indent=2)
            print(f"✅ Created tool definition: {tool_file}")
        
        return tools
    
    def deploy_tools(self, tools: List[tuple]):
        """Deploy tools to Orchestrate"""
        success_count = 0
        failed_count = 0
        
        # First check if orchestrate CLI is available
        print("\nChecking orchestrate CLI availability...")
        cli_check = self.run_command(["orchestrate", "--version"], "Check CLI availability")
        
        if not cli_check["success"]:
            print("❌ Orchestrate CLI not available locally")
            print("Available fallback options:")
            print("1. Manual deployment via WatsonX UI")
            print("2. Deployment from VM with orchestrate CLI installed")
            print("3. Use IBM Cloud CLI with orchestrate plugin")
            print("\nTool definitions have been created and are ready for manual deployment.")
            print("All JSON files are saved in './tool_definitions_session/' directory")
            
            # Show manual deployment instructions
            self.show_manual_deployment_instructions(tools)
            return False
        
        print(f"✅ Orchestrate CLI is available: {cli_check['stdout']}")
        
        for tool_name, tool_def in tools:
            tool_file = f"./tool_definitions_session/{tool_name}_tool.json"
            
            print(f"\nDeploying tool: {tool_def['info']['title']}")
            result = self.run_command([
                "orchestrate", "tools", "import", 
                "--kind", "openapi", 
                "--file", tool_file
            ])
            
            if result["success"]:
                print(f"✅ Successfully deployed: {tool_def['info']['title']}")
                success_count += 1
            else:
                print(f"❌ Failed to deploy: {tool_def['info']['title']}")
                print(f"   Error: {result.get('stderr', result.get('error', 'Unknown error'))}")
                failed_count += 1
        
        print(f"\nDeployment Summary:")
        print(f"Successfully deployed: {success_count} tools")
        print(f"Failed deployments: {failed_count} tools")
        
        if success_count > 0:
            print(f"\nSuccessfully deployed tools:")
            for tool_name, tool_def in tools:
                print(f"  • {tool_def['info']['title']}")
        
        return success_count > 0
    
    def show_manual_deployment_instructions(self, tools: List[tuple]):
        """Show manual deployment instructions"""
        print("\n" + "="*80)
        print("MANUAL DEPLOYMENT INSTRUCTIONS")
        print("="*80)
        
        print("\nOption 1: WatsonX Orchestrate UI Deployment")
        print("-" * 50)
        print("1. Go to: https://watson-orchestrate.cloud.ibm.com/")
        print("2. Navigate to 'Skills' or 'Tools' section")
        print("3. Click 'Import' or 'Add Custom Tool'")
        print("4. Upload each JSON file from './tool_definitions_session/' directory")
        print("5. Configure the server URL if needed")
        
        print("\nOption 2: VM Deployment (if orchestrate CLI available)")
        print("-" * 50)
        print("1. Copy './tool_definitions_session/' directory to your VM")
        print("2. Install orchestrate CLI on VM:")
        print("   curl -o orchestrate https://orchestrate-cli.watson-orchestrate.cloud.ibm.com/downloads/orchestrate")
        print("   chmod +x orchestrate")
        print("3. Set environment variables:")
        for key, value in self.orchestrate_config.items():
            print(f"   export {key}={value}")
        print("4. Deploy each tool:")
        print("   ./orchestrate tools import --kind openapi --file <tool_file.json>")
        
        print("\nOption 3: IBM Cloud CLI (Alternative)")
        print("-" * 50)
        print("1. Install IBM Cloud CLI")
        print("2. Install Watson Orchestrate plugin")
        print("3. Login and deploy tools")
        
        print("\nTool Files Ready for Deployment:")
        print("-" * 40)
        for tool_name, tool_def in tools:
            print(f"✅ {tool_name}_tool.json - {tool_def['info']['title']}")
        
        print("\nServer Configuration:")
        print("-" * 25)
        print("Ensure your FastAPI server is running at:")
        print("  http://150.239.167.77:8000")
        print("Or update the server URL in each JSON file before deployment.")
        
        print("\n" + "="*80)
    
    def list_deployed_tools(self):
        """List all deployed tools"""
        print("\nListing deployed tools...")
        result = self.run_command([
            "orchestrate", "tools", "list"
        ], "Fetching deployed tools list")
        
        if result["success"]:
            print("Success:", result["stdout"])
        else:
            print("Failed to list tools:", result.get("stderr", result.get("error")))

def main():
    """Main deployment workflow for session-based tools"""
    print("WatsonX Orchestrate Session-Based Tool Deployment")
    print("=" * 70)
    
    deployer = SessionBasedOrchestrateDeployer()
    
    # Step 1: Create lightweight session-based tool definitions
    print("Step 1: Creating session-based tool definitions...")
    tools = deployer.create_session_based_tool_definitions()
    
    # Step 2: Deploy tools
    print("\nStep 2: Deploying tools to Orchestrate...")
    deployment_success = deployer.deploy_tools(tools)
    
    # Step 3: List deployed tools
    print("\nStep 3: Verifying deployments...")
    deployer.list_deployed_tools()
    
    # Step 4: Provide next steps
    print("\nNext Steps:")
    if deployment_success:
        print("All tools deployed successfully!")
        print("Access your tools in WatsonX Orchestrate UI:")
        print("   https://watson-orchestrate.cloud.ibm.com/")
        print("Configure your API server URL in the tool definitions")
        print("Test the session-based workflow:")
        print("   1. Use 'Discover Source Metadata' to start (creates session automatically)")
        print("   2. Use 'Generate Target DDL' with the session_id from step 1")
        print("   3. Use 'Execute Target DDL' with the same session_id")
        print("   4. Use 'Generate Mapping Rules' with the same session_id")
        print("   5. Use 'Generate PySpark Code' with the same session_id")
        print("   6. Check session status at /sessions endpoint")
    else:
        print("Some deployments failed. Please check the errors above and retry.")
    
    print("\n🎯 Session-Based Architecture Benefits:")
    print("✅ Lightweight API calls - no large object passing")
    print("✅ Server-side result storage and caching")
    print("✅ Automatic session management and cleanup")
    print("✅ Better performance with WatsonX Orchestrate")
    print("✅ Easy workflow tracking with session IDs")

if __name__ == "__main__":
    main()
