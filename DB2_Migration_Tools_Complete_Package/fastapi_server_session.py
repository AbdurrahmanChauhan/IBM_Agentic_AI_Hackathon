#!/usr/bin/env python3
"""
FastAPI Server for DB2 Migration Tools - Session-Based Architecture
Serves the migration tools as REST API endpoints for WatsonX Orchestrate
Uses server-side session management to avoid passing large objects
"""

import os
import sys
import json
import traceback
import uvicorn
import site
from datetime import datetime
from typing import Dict, List, Optional, Union

# Add CLI driver directory for IBM DB2 support (Linux fix)
def setup_db2_cli_driver_linux():
    """Download and set up IBM DB2 CLI driver from COS"""
    import ibm_boto3
    from ibm_botocore.client import Config

    try:
        # === CONFIGURATION SECTION ===
        COS_API_KEY = "1IPSn0nsw6PZ0D9iVViooUOG5U_aZiRHB5a_gfyOEsnC"
        COS_RESOURCE_CRN = "crn:v1:bluemix:public:cloud-object-storage:global:a/2161ed6c66034f1b8e46865eb02bc732:c4fbe800-7d44-4903-98d3-9bdb65e7fc58::"
        COS_ENDPOINT = "https://s3.jp-tok.cloud-object-storage.appdomain.cloud"
        COS_BUCKET = "cloud-object-storage-cos-standard-dun"

        COS_PREFIX = "clidriver_linux"
        LOCAL_CLIDRIVER_PATH = "/tmp/clidriver_linux"

        # === DOWNLOAD clidriver FROM COS ===
        cos = ibm_boto3.client(
            "s3",
            ibm_api_key_id=COS_API_KEY,
            ibm_service_instance_id=COS_RESOURCE_CRN,
            config=Config(signature_version="oauth"),
            endpoint_url=COS_ENDPOINT
        )

        paginator = cos.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=COS_BUCKET, Prefix=COS_PREFIX):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if key.endswith("/"):
                    continue
                relative_path = key[len(COS_PREFIX):].lstrip("/")
                local_file_path = os.path.join(LOCAL_CLIDRIVER_PATH, relative_path)
                os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
                cos.download_file(COS_BUCKET, key, local_file_path)

        # === SET ENVIRONMENT VARIABLES ===
        os.environ["LD_LIBRARY_PATH"] = os.path.join(LOCAL_CLIDRIVER_PATH, "lib")
        os.environ["IBM_DB_HOME"] = LOCAL_CLIDRIVER_PATH
        print(f"[DB2] clidriver setup complete at {LOCAL_CLIDRIVER_PATH}")
        return True

    except Exception as e:
        print(f"[ERROR] Failed to set up DB2 CLI driver from COS: {e}")
        return False
    
# Add CLI driver directory for IBM DB2 support (Windows fix)
def setup_db2_cli_driver_windows():
    """Setup IBM DB2 CLI driver path for Windows"""
    try:
        # Try multiple possible locations
        possible_paths = [
            "C:\\Users\\abdurrahman.chauhan\\AppData\\Local\\Programs\\Python\\Python311\\Lib\\site-packages\\clidriver\\bin",
            os.path.join(site.getsitepackages()[0], "clidriver", "bin"),
            os.path.join(sys.prefix, "Lib", "site-packages", "clidriver", "bin"),
        ]
        
        for cli_driver_path in possible_paths:
            if os.path.exists(cli_driver_path):
                if cli_driver_path not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = f"{cli_driver_path};{os.environ.get('PATH', '')}"
                    print(f"[INFO] Added CLI driver to PATH: {cli_driver_path}")
                return True
        
        print("[WARNING] IBM DB2 CLI driver not found in standard locations")
        return False
        
    except Exception as e:
        print(f"[WARNING] Could not setup CLI driver path: {e}")
        return False

# Setup DB2 CLI driver based on OS
import platform
if platform.system().lower() == 'linux':
    setup_db2_cli_driver_linux()
else:
    setup_db2_cli_driver_windows()

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

# Add path for importing our tools
sys.path.append('../src')
sys.path.append('..')
sys.path.append('.')  # Add current directory

# Import session manager
from session_manager import session_manager

# Import our comprehensive migration tools
try:
    from comprehensive_migration_tools import (
        extract_schema_tables,
        discover_source_metadata,
        generate_target_ddl,
        execute_target_ddl,
        generate_mapping_rules,
        generate_ai_enhanced_pyspark_code,
        automated_db2_migration_pipeline
    )
    print("✅ Migration tools imported successfully")
except ImportError as e:
    print(f"❌ Error importing migration tools: {e}")
    sys.exit(1)

# Initialize FastAPI app
app = FastAPI(
    title="DB2 Migration Tools API - Session Based",
    description="Session-based DB2 migration tools for IBM WatsonX Orchestrate",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for Orchestrate integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === DEFAULT CONNECTION STRING ===
DEFAULT_CONNECTION_STRING = "DATABASE=bludb;HOSTNAME=26e9b519-6fea-4013-addb-8f232cbc3e92-ussouth.bt1ibm.db2.ibmappdomain.cloud;PORT=30350;SECURITY=SSL;UID=197b3158;PWD=vd1f93wGUIHi80qL"

# === REQUEST/RESPONSE MODELS ===

class CreateSessionRequest(BaseModel):
    source_schema: Optional[str] = Field(None, description="Source schema name", example="DATAPIPESRC")
    target_schema: Optional[str] = Field(None, description="Target schema name", example="DATAPIPETGT")
    table_names: Optional[Union[List[str], str]] = Field(None, description="List of table names", example=["CREDIT_SCORE"])
    description: Optional[str] = Field(None, description="Session description")

class ExtractTablesRequest(BaseModel):
    source_schema: str = Field(..., description="Source schema name", example="DATAPIPESRC")
    connection_string: Optional[str] = Field(default=None, description="DB2 connection string (optional, uses default if not provided)")
    include_views: Optional[bool] = Field(False, description="Whether to include views in the results")

class DiscoverMetadataRequest(BaseModel):
    session_id: Optional[str] = Field(None, description="Existing session ID (optional, creates new if not provided)")
    source_schema: str = Field(..., description="Source schema name", example="DATAPIPESRC")
    table_names: Union[List[str], str] = Field(..., description="List of table names to analyze", example=["CREDIT_SCORE"])
    connection_string: Optional[str] = Field(default=None, description="DB2 connection string (optional, uses default if not provided)")

class GenerateDDLRequest(BaseModel):
    session_id: str = Field(..., description="Session ID containing discovery results")
    target_schema: str = Field(..., description="Target schema name", example="DATAPIPETGT")
    table_mapping: Optional[Union[Dict[str, str], str]] = Field(default=None, description="Optional table name mapping")

class ExecuteDDLRequest(BaseModel):
    session_id: str = Field(..., description="Session ID containing DDL results")
    force_recreate: Union[bool, str] = Field(False, description="Whether to recreate existing tables")
    connection_string: Optional[str] = Field(default=None, description="Target database connection string (optional, uses default if not provided)")

class GenerateMappingRequest(BaseModel):
    session_id: str = Field(..., description="Session ID containing discovery and execution results")
    mapping_strategy: str = Field("intelligent", description="Mapping strategy (direct, intelligent, custom)")

class GenerateCodeRequest(BaseModel):
    session_id: str = Field(..., description="Session ID containing mapping rules")
    output_file_path: Optional[str] = Field(None, description="Path to save generated code")
    use_ai_enhancement: bool = Field(True, description="Whether to use AI enhancement")

class AutomatedPipelineRequest(BaseModel):
    source_schema: str = Field(..., description="Source schema name", example="DATAPIPESRC")
    target_schema: str = Field(..., description="Target schema name", example="DATAPIPETGT")
    table_names: Union[List[str], str] = Field(..., description="List of table names", example=["CREDIT_SCORE"])
    mapping_strategy: str = Field("intelligent", description="Mapping strategy")
    force_recreate_targets: Union[bool, str] = Field(False, description="Recreate existing tables")
    execute_migration: Union[bool, str] = Field(False, description="Execute data migration")
    output_directory: Optional[str] = Field(None, description="Output directory")
    source_connection_string: Optional[str] = Field(default=None, description="Source connection string (optional, uses default if not provided)")
    target_connection_string: Optional[str] = Field(default=None, description="Target connection string (optional, uses default if not provided)")

# === HELPER FUNCTIONS ===

def safe_json_parse(value, field_name: str = "field"):
    """Safely parse JSON string to object, handling WatsonX string serialization issues"""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            print(f"[WARNING] Failed to parse {field_name} as JSON: {value}")
            return value
    return value

def ensure_list(value, field_name: str = "field"):
    """Ensure a value is a list, handling WatsonX serialization"""
    if isinstance(value, str):
        if value.startswith('[') and value.endswith(']'):
            try:
                return json.loads(value)
            except:
                return [value.strip("[]'\"")]
        return [value.strip("'\"")]
    elif isinstance(value, list):
        return value
    else:
        print(f"[WARNING] {field_name} is not a list or string: {type(value)}")
        return [str(value)]

def ensure_boolean(value, field_name: str = "field"):
    """Ensure a value is a boolean, handling WatsonX string serialization"""
    if isinstance(value, bool):
        return value
    elif isinstance(value, str):
        if value.lower() in ['true', '1', 'yes', 'on']:
            return True
        elif value.lower() in ['false', '0', 'no', 'off']:
            return False
        else:
            print(f"[WARNING] {field_name} string '{value}' not recognized as boolean, defaulting to False")
            return False
    else:
        print(f"[WARNING] {field_name} is not a boolean or string: {type(value)}, defaulting to False")
        return False

def get_connection_string(provided_conn_str: Optional[str]) -> str:
    """Get connection string, using default if none provided or if invalid"""
    if not provided_conn_str or not provided_conn_str.strip():
        print("🔗 Using default connection string")
        return DEFAULT_CONNECTION_STRING
    
    # Check for placeholder or invalid strings
    invalid_strings = ["STRING", "string", "null", "undefined", "None", "placeholder"]
    if provided_conn_str.strip().upper() in [s.upper() for s in invalid_strings]:
        print(f"🔗 Invalid connection string '{provided_conn_str}', using default")
        return DEFAULT_CONNECTION_STRING
    
    # Basic validation for DB2 connection string format
    required_fields = ["DATABASE=", "HOSTNAME=", "UID=", "PWD="]
    for field in required_fields:
        if field not in provided_conn_str.upper():
            print(f"🔗 Connection string missing {field}, using default")
            return DEFAULT_CONNECTION_STRING
    
    return provided_conn_str.strip()

# === API ENDPOINTS ===

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "DB2 Migration Tools API - Session Based",
        "version": "2.0.0",
        "description": "Session-based DB2 migration tools for WatsonX Orchestrate",
        "architecture": "Server-side session storage with lightweight API calls",
        "endpoints": {
            "session_management": {
                "create_session": "/create-session",
                "list_sessions": "/sessions",
                "get_session": "/sessions/{session_id}",
                "delete_session": "/sessions/{session_id}"
            },
            "migration_pipeline": {
                "discover_metadata": "/discover-metadata",
                "generate_ddl": "/generate-ddl", 
                "execute_ddl": "/execute-ddl",
                "generate_mapping_rules": "/generate-mapping-rules",
                "generate_pyspark_code": "/generate-pyspark-code",
                "automated_pipeline": "/automated-pipeline"
            }
        },
        "documentation": {
            "swagger_ui": "/docs",
            "redoc": "/redoc",
            "openapi_json": "/openapi.json"
        },
        "key_features": [
            "Session-based architecture - no large object passing",
            "Server-side result storage and caching", 
            "Lightweight API calls with session IDs",
            "Automatic session cleanup and management",
            "WatsonX Orchestrate optimized responses"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "DB2 Migration Tools API",
        "active_sessions": len(session_manager.sessions),
        "architecture": "session-based"
    }

# === SESSION MANAGEMENT ENDPOINTS ===

@app.post("/create-session")
async def create_session_endpoint(request: CreateSessionRequest):
    """Create a new migration session"""
    try:
        # Clean input data
        table_names = ensure_list(request.table_names) if request.table_names else []
        
        # Create session
        session_id = session_manager.create_session(
            source_schema=request.source_schema,
            target_schema=request.target_schema,
            table_names=table_names
        )
        
        session_summary = session_manager.get_session_summary(session_id)
        
        return {
            "success": True,
            "session_id": session_id,
            "message": "Migration session created successfully",
            "session_info": session_summary
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Failed to create session: {str(e)}"
            }
        )

@app.get("/sessions")
async def list_sessions():
    """List all active sessions"""
    try:
        # Clean up expired sessions first
        cleaned = session_manager.cleanup_expired_sessions()
        sessions = session_manager.list_sessions()
        
        return {
            "success": True,
            "total_sessions": len(sessions),
            "cleaned_sessions": cleaned,
            "sessions": sessions
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Failed to list sessions: {str(e)}"
            }
        )

@app.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """Get detailed session information"""
    try:
        session_summary = session_manager.get_session_summary(session_id)
        if not session_summary:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"Session {session_id} not found"
                }
            )
        
        return {
            "success": True,
            "session_info": session_summary
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Failed to get session info: {str(e)}"
            }
        )

@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a specific session"""
    try:
        success = session_manager.delete_session(session_id)
        if success:
            return {
                "success": True,
                "message": f"Session {session_id} deleted successfully"
            }
        else:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"Session {session_id} not found"
                }
            )
            
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Failed to delete session: {str(e)}"
            }
        )

# === MIGRATION PIPELINE ENDPOINTS ===

@app.post("/extract-schema-tables")
async def extract_schema_tables_endpoint(request: ExtractTablesRequest):
    """Extract all available tables from a source schema"""
    try:
        # Clean and validate input
        conn_str = get_connection_string(request.connection_string)
        include_views = ensure_boolean(request.include_views, "include_views")
        
        print(f"📋 Extracting tables from schema: {request.source_schema}, include_views: {include_views}")
        
        # Call the table extraction tool using LangChain invoke method
        result = extract_schema_tables.invoke({
            "source_schema": request.source_schema,
            "connection_string": conn_str,
            "include_views": include_views
        })
        
        print(f"📋 Table extraction result status: {result.get('status')}")
        
        if result.get("status") == "success":
            return {
                "status": "success",
                "message": f"Found {result.get('total_objects', 0)} objects in schema '{request.source_schema}'",
                "source_schema": request.source_schema,
                "tables": result.get("tables", []),
                "summary": {
                    "total_tables": result.get("total_tables", 0),
                    "total_views": result.get("total_views", 0),
                    "total_objects": result.get("total_objects", 0),
                    "include_views": result.get("include_views", False)
                }
            }
        else:
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": result.get("message", "Failed to extract tables from schema"),
                    "details": result.get("error_details", "Unknown error")
                }
            )
            
    except Exception as e:
        error_msg = f"Error extracting tables from schema: {str(e)}"
        print(f"❌ {error_msg}")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": error_msg,
                "traceback": traceback.format_exc()
            }
        )

@app.post("/discover-metadata")
async def discover_metadata_endpoint(request: DiscoverMetadataRequest):
    """Discover source table metadata and store in session"""
    try:
        # Get or create session
        session_id = request.session_id
        if not session_id:
            # Create new session
            session_id = session_manager.create_session(
                source_schema=request.source_schema,
                table_names=ensure_list(request.table_names)
            )
            print(f"🆕 Created new session: {session_id}")
        
        # Clean and validate input
        table_names = ensure_list(request.table_names, "table_names")
        conn_str = get_connection_string(request.connection_string)
        
        print(f"🔍 Discovering metadata for session {session_id}, schema: {request.source_schema}, tables: {table_names}")
        
        # Call the discovery tool using LangChain invoke method
        result = discover_source_metadata.invoke({
            "source_schema": request.source_schema,
            "table_names": table_names,
            "connection_string": conn_str
        })
        
        # Store result in session
        print(f"🔍 Discovery result status: {result.get('status')}")
        if result.get("status") == "success":
            storage_success = session_manager.store_discovery_result(session_id, result)
            print(f"✅ Discovery results stored in session {session_id}: {storage_success}")
            
            # Verify storage by checking session data
            session_data = session_manager.get_session(session_id)
            if session_data:
                has_discovery = session_data.has_data("discovery_result")
                print(f"🔍 Session {session_id} has discovery_result: {has_discovery}")
            else:
                print(f"❌ Session {session_id} not found after storage attempt")
        else:
            print(f"⚠️ Discovery status is not 'success': {result.get('status')}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": session_id,
            "status": result.get("status", "unknown"),
            "total_tables_found": result.get("total_tables_found", 0),
            "total_columns_discovered": result.get("total_columns_discovered", 0),
            "message": f"Discovery completed. Results stored in session {session_id}",
            "next_step": "Use generate-ddl endpoint with this session_id",
            "complete_results": result  # Include full discovery results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in discover_metadata: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Discovery failed: {str(e)}",
                "details": traceback.format_exc()
            }
        )

@app.post("/generate-ddl")
async def generate_ddl_endpoint(request: GenerateDDLRequest):
    """Generate target DDL statements using session data with fallback mechanism"""
    try:
        print(f"🔧 Generating DDL for session {request.session_id}, target schema: {request.target_schema}")
        
        # Get discovery result from session
        discovery_result = session_manager.get_discovery_result(request.session_id)
        
        print(f"🔍 DISCOVERY RESULT DEBUG:")
        print(f"  Type: {type(discovery_result)}")
        print(f"  Is None: {discovery_result is None}")
        print(f"  Value: {discovery_result}")
        
        if not discovery_result:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"No discovery results found in session {request.session_id}. Run discover-metadata first.",
                    "debug_info": {
                        "session_id": request.session_id,
                        "discovery_result_type": str(type(discovery_result)),
                        "discovery_result_value": str(discovery_result)
                    }
                }
            )
        
        # Validate that discovered_tables exists and is not None
        discovered_tables = discovery_result.get("discovered_tables")
        if discovered_tables is None:
            # FALLBACK MECHANISM: Try to get session metadata and re-discover
            session_info = session_manager.get_session_info(request.session_id)
            if session_info and session_info.get("data", {}).get("source_schema") and session_info.get("data", {}).get("table_names"):
                print("🔄 FALLBACK: Attempting to re-discover metadata from session info")
                
                try:
                    # Re-run discovery using session metadata
                    fallback_result = discover_source_metadata.invoke({
                        "source_schema": session_info["data"]["source_schema"],
                        "table_names": session_info["data"]["table_names"],
                        "connection_string": get_connection_string(None)
                    })
                    
                    if fallback_result.get("status") == "success":
                        # Store the fallback result and use it
                        session_manager.store_discovery_result(request.session_id, fallback_result)
                        discovery_result = fallback_result
                        discovered_tables = discovery_result.get("discovered_tables")
                        print("✅ FALLBACK: Successfully re-discovered metadata")
                    else:
                        print("❌ FALLBACK: Re-discovery failed")
                except Exception as fallback_error:
                    print(f"❌ FALLBACK ERROR: {fallback_error}")
            
            # If fallback didn't work, return detailed error
            if discovered_tables is None:
                return JSONResponse(
                    status_code=400,
                    content={
                        "error": True,
                        "message": f"Discovery result in session {request.session_id} has no 'discovered_tables' data. The discovery may have been incomplete.",
                        "debug_info": {
                            "discovery_result_keys": list(discovery_result.keys()) if hasattr(discovery_result, 'keys') else [],
                            "discovery_result_status": discovery_result.get("status"),
                            "session_info_available": bool(session_info),
                            "fallback_attempted": True
                        }
                    }
                )
        
        if not isinstance(discovered_tables, dict):
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": f"Discovery result 'discovered_tables' is not a dictionary. Got {type(discovered_tables)}",
                    "debug_info": {
                        "discovered_tables_type": str(type(discovered_tables)),
                        "discovered_tables_value": str(discovered_tables)
                    }
                }
            )
        
        if not discovered_tables:
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": f"Discovery result 'discovered_tables' is empty. No tables were discovered in session {request.session_id}"
                }
            )
        
        # Clean table mapping if provided
        table_mapping = safe_json_parse(request.table_mapping) if request.table_mapping else {}
        
        # Additional safety checks for WatsonX serialization issues
        if isinstance(table_mapping, str) and table_mapping.strip() in ["", "{}", "null", "undefined"]:
            table_mapping = {}
        
        print(f"🔍 DEBUG: table_mapping type: {type(table_mapping)}, value: {table_mapping}")
        
        try:
            # Call the DDL generation tool using LangChain invoke method
            result = generate_target_ddl.invoke({
                "source_metadata": discovery_result,
                "target_schema": request.target_schema,
                "table_mapping": table_mapping
            })
            
            print(f"🔍 DDL GENERATION RESULT:")
            print(f"  Status: {result.get('status')}")
            print(f"  Message: {result.get('message')}")
            
        except Exception as ddl_error:
            import traceback
            error_trace = traceback.format_exc()
            print(f"❌ DDL Generation Error: {ddl_error}")
            print(f"🔍 DEBUG INFO:")
            print(f"  source_metadata type: {type(discovery_result)}")
            print(f"  target_schema type: {type(request.target_schema)}")
            print(f"  table_mapping type: {type(table_mapping)}")
            print(f"  Full traceback: {error_trace}")
            
            # Return detailed error information
            return JSONResponse(
                status_code=500,
                content={
                    "error": True,
                    "message": f"DDL generation failed: {str(ddl_error)}",
                    "debug_info": {
                        "source_metadata_type": str(type(discovery_result)),
                        "target_schema_type": str(type(request.target_schema)),
                        "table_mapping_type": str(type(table_mapping)),
                        "discovery_status": discovery_result.get("status") if discovery_result else "No discovery result",
                        "discovered_tables_available": "discovered_tables" in discovery_result if discovery_result else False,
                        "error_traceback": error_trace
                    }
                }
            )
        
        # Check if DDL generation was successful
        if result.get("status") == "error":
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": f"DDL generation failed: {result.get('message', 'Unknown error')}",
                    "debug_info": result.get("debug_info", {})
                }
            )
        
        # Store result in session
        if result.get("status") == "success":
            session_manager.store_ddl_result(request.session_id, result)
            print(f"✅ DDL generation results stored in session {request.session_id}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": request.session_id,
            "status": result.get("status", "unknown"),
            "total_ddl_statements": len(result.get("generated_ddl", {})),
            "message": f"DDL generation completed. Results stored in session {request.session_id}",
            "next_step": "Use execute-ddl endpoint with this session_id",
            "complete_results": result  # Include full DDL generation results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ Error in generate_ddl: {e}")
        print(f"📄 Full traceback: {error_trace}")
        
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"DDL generation failed: {str(e)}",
                "details": error_trace
            }
        )

@app.post("/debug-ddl-request")
async def debug_ddl_request(request: GenerateDDLRequest):
    """Debug endpoint to understand WatsonX parameter issues with DDL generation"""
    try:
        debug_info = {
            "timestamp": datetime.now().isoformat(),
            "request_received": True,
            "session_id": request.session_id,
            "session_id_type": str(type(request.session_id)),
            "target_schema": request.target_schema,
            "target_schema_type": str(type(request.target_schema)),
            "table_mapping_raw": request.table_mapping,
            "table_mapping_type": str(type(request.table_mapping))
        }
        
        # Check if session exists
        session = session_manager.get_session(request.session_id)
        if session:
            debug_info["session_exists"] = True
            debug_info["session_data_keys"] = list(session.data.keys()) if hasattr(session, 'data') else []
        else:
            debug_info["session_exists"] = False
        
        # Try to get discovery result
        discovery_result = session_manager.get_discovery_result(request.session_id)
        if discovery_result:
            debug_info["discovery_result_exists"] = True
            debug_info["discovery_result_type"] = str(type(discovery_result))
            debug_info["discovery_result_status"] = discovery_result.get("status")
            debug_info["discovery_result_keys"] = list(discovery_result.keys()) if hasattr(discovery_result, 'keys') else []
            
            # Check discovered_tables specifically
            discovered_tables = discovery_result.get("discovered_tables")
            debug_info["discovered_tables_type"] = str(type(discovered_tables))
            debug_info["discovered_tables_is_none"] = discovered_tables is None
            debug_info["discovered_tables_keys"] = list(discovered_tables.keys()) if discovered_tables and hasattr(discovered_tables, 'keys') else []
        else:
            debug_info["discovery_result_exists"] = False
        
        return {
            "success": True,
            "message": "Debug information collected successfully",
            "debug_info": debug_info
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "error_type": str(type(e)),
            "debug_info": {
                "request_str": str(request),
                "error_occurred": True
            }
        }

@app.post("/execute-ddl")
async def execute_ddl_endpoint(request: ExecuteDDLRequest):
    """Execute target DDL statements using session data with server-side DDL generation fallback"""
    try:
        print(f"🔨 Starting DDL execution for session {request.session_id}")
        
        # Get DDL result from session
        ddl_result = session_manager.get_ddl_result(request.session_id)
        
        # FALLBACK MECHANISM: If no DDL result, try to generate it server-side
        if not ddl_result:
            print("🔄 FALLBACK: No DDL result found, attempting server-side DDL generation")
            
            # Get discovery result from session
            discovery_result = session_manager.get_discovery_result(request.session_id)
            if not discovery_result:
                return JSONResponse(
                    status_code=404,
                    content={
                        "error": True,
                        "message": f"No DDL or discovery results found in session {request.session_id}. Run discover-metadata and generate-ddl first."
                    }
                )
            
            # Get session metadata for target schema
            session = session_manager.get_session(request.session_id)
            target_schema = session.metadata.get("target_schema") if session else None
            
            if not target_schema:
                # Try to extract from session data
                session_info = session_manager.get_session_info(request.session_id)
                if session_info and session_info.get("data", {}).get("target_schema"):
                    target_schema = session_info["data"]["target_schema"]
                else:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "error": True,
                            "message": "Target schema not found in session metadata and cannot execute DDL"
                        }
                    )
            
            print(f"🔄 FALLBACK: Generating DDL server-side for target schema: {target_schema}")
            
            try:
                # Generate DDL server-side
                fallback_ddl_result = generate_target_ddl.invoke({
                    "source_metadata": discovery_result,
                    "target_schema": target_schema,
                    "table_mapping": {}
                })
                
                if fallback_ddl_result.get("status") == "success":
                    # Store the generated DDL result
                    session_manager.store_ddl_result(request.session_id, fallback_ddl_result)
                    ddl_result = fallback_ddl_result
                    print("✅ FALLBACK: Successfully generated DDL server-side")
                else:
                    return JSONResponse(
                        status_code=400,
                        content={
                            "error": True,
                            "message": f"Server-side DDL generation failed: {fallback_ddl_result.get('message', 'Unknown error')}",
                            "debug_info": fallback_ddl_result.get("debug_info", {})
                        }
                    )
                    
            except Exception as fallback_error:
                import traceback
                error_trace = traceback.format_exc()
                print(f"❌ FALLBACK ERROR: {fallback_error}")
                print(f"📄 Fallback traceback: {error_trace}")
                
                return JSONResponse(
                    status_code=500,
                    content={
                        "error": True,
                        "message": f"Server-side DDL generation failed: {str(fallback_error)}",
                        "debug_info": {
                            "error_type": str(type(fallback_error)),
                            "error_trace": error_trace
                        }
                    }
                )
        
        # Get session metadata for target schema
        session = session_manager.get_session(request.session_id)
        target_schema = session.metadata.get("target_schema") if session else None
        
        if not target_schema:
            # Try to extract target schema from DDL result
            target_schema = ddl_result.get("target_schema")
            
        if not target_schema:
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": "Target schema not found in session metadata or DDL result"
                }
            )
        
        # Clean inputs
        force_recreate = ensure_boolean(request.force_recreate, "force_recreate")
        conn_str = get_connection_string(request.connection_string)
        
        print(f"� Executing DDL for target schema: {target_schema}, force_recreate: {force_recreate}")
        
        try:
            # Call the DDL execution tool using LangChain invoke method
            result = execute_target_ddl.invoke({
                "ddl_metadata": ddl_result,
                "target_schema": target_schema,
                "force_recreate": force_recreate,
                "connection_string": conn_str
            })
            
            print(f"🔍 DDL EXECUTION RESULT:")
            print(f"  Status: {result.get('status')}")
            print(f"  Message: {result.get('message')}")
            
        except Exception as execution_error:
            import traceback
            error_trace = traceback.format_exc()
            print(f"❌ DDL Execution Error: {execution_error}")
            print(f"📄 Full traceback: {error_trace}")
            
            return JSONResponse(
                status_code=500,
                content={
                    "error": True,
                    "message": f"DDL execution failed: {str(execution_error)}",
                    "debug_info": {
                        "error_type": str(type(execution_error)),
                        "error_trace": error_trace,
                        "ddl_result_available": bool(ddl_result),
                        "target_schema": target_schema,
                        "force_recreate": force_recreate
                    }
                }
            )
        
        # Check if execution was successful
        if result.get("status") == "error":
            return JSONResponse(
                status_code=400,
                content={
                    "error": True,
                    "message": f"DDL execution failed: {result.get('message', 'Unknown error')}",
                    "debug_info": result.get("debug_info", {})
                }
            )
        
        # Store result in session
        if result.get("status") == "success":
            session_manager.store_execution_result(request.session_id, result)
            print(f"✅ DDL execution results stored in session {request.session_id}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": request.session_id,
            "status": result.get("status", "unknown"),
            "tables_created_count": len(result.get("created_tables", {})),
            "message": f"DDL execution completed. Results stored in session {request.session_id}",
            "next_step": "Use generate-mapping-rules endpoint with this session_id",
            "complete_results": result  # Include full execution results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"❌ Error in execute_ddl: {e}")
        print(f"📄 Full traceback: {error_trace}")
        
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"DDL execution failed: {str(e)}",
                "details": error_trace
            }
        )

@app.post("/generate-mapping-rules")
async def generate_mapping_rules_endpoint(request: GenerateMappingRequest):
    """Generate mapping rules using session data"""
    try:
        # Get discovery and execution results from session
        discovery_result = session_manager.get_discovery_result(request.session_id)
        execution_result = session_manager.get_execution_result(request.session_id)
        
        if not discovery_result:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"No discovery results found in session {request.session_id}"
                }
            )
        
        if not execution_result:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"No execution results found in session {request.session_id}"
                }
            )
        
        print(f"🗺️ Generating mapping rules for session {request.session_id}")
        
        # Call the mapping rules generation tool using LangChain invoke method
        result = generate_mapping_rules.invoke({
            "source_metadata": discovery_result,
            "target_execution_result": execution_result,
            "mapping_strategy": request.mapping_strategy
        })
        
        # Store result in session
        if result.get("status") == "success":
            session_manager.store_mapping_result(request.session_id, result)
            print(f"✅ Mapping rules stored in session {request.session_id}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": request.session_id,
            "status": result.get("status", "unknown"),
            "total_mappings": len(result.get("mapping_rules", {})),
            "message": f"Mapping rules generation completed. Results stored in session {request.session_id}",
            "next_step": "Use generate-pyspark-code endpoint with this session_id",
            "complete_results": result  # Include full mapping rules results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in generate_mapping_rules: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Mapping rules generation failed: {str(e)}",
                "details": traceback.format_exc()
            }
        )

@app.post("/generate-pyspark-code")
async def generate_pyspark_code_endpoint(request: GenerateCodeRequest):
    """Generate AI-enhanced PySpark code using session data"""
    try:
        # Get mapping rules from session
        mapping_result = session_manager.get_mapping_result(request.session_id)
        if not mapping_result:
            return JSONResponse(
                status_code=404,
                content={
                    "error": True,
                    "message": f"No mapping rules found in session {request.session_id}. Run generate-mapping-rules first."
                }
            )
        
        print(f"🐍 Generating PySpark code for session {request.session_id}")
        
        # Call the PySpark code generation tool using LangChain invoke method
        result = generate_ai_enhanced_pyspark_code.invoke({
            "mapping_rules_result": mapping_result,
            "output_file_path": request.output_file_path,
            "use_ai_enhancement": request.use_ai_enhancement
        })
        
        # Store result in session
        if result.get("status") == "success":
            session_manager.store_pyspark_result(request.session_id, result)
            print(f"✅ PySpark code stored in session {request.session_id}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": request.session_id,
            "status": result.get("status", "unknown"),
            "ai_enhanced": result.get("ai_enhanced", False),
            "code_length": len(result.get("pyspark_code", "")),
            "message": f"PySpark code generation completed. Results stored in session {request.session_id}",
            "next_step": "Migration pipeline complete! Use session endpoints to retrieve results.",
            "complete_results": result  # Include full PySpark code results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in generate_pyspark_code: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"PySpark code generation failed: {str(e)}",
                "details": traceback.format_exc()
            }
        )

@app.post("/automated-pipeline")
async def automated_pipeline_endpoint(request: AutomatedPipelineRequest):
    """Run complete automated pipeline and store all results in session"""
    try:
        # Clean input data
        table_names = ensure_list(request.table_names, "table_names")
        force_recreate = ensure_boolean(request.force_recreate_targets, "force_recreate_targets")
        execute_migration = ensure_boolean(request.execute_migration, "execute_migration")
        source_conn_str = get_connection_string(request.source_connection_string)
        target_conn_str = get_connection_string(request.target_connection_string)
        
        # Create session for pipeline
        session_id = session_manager.create_session(
            source_schema=request.source_schema,
            target_schema=request.target_schema,
            table_names=table_names
        )
        
        print(f"🚀 Running automated pipeline in session {session_id}")
        
        # Call the automated pipeline tool using LangChain invoke method
        result = automated_db2_migration_pipeline.invoke({
            "source_schema": request.source_schema,
            "target_schema": request.target_schema,
            "table_names": table_names,
            "mapping_strategy": request.mapping_strategy,
            "force_recreate_targets": force_recreate,
            "execute_migration": execute_migration,
            "output_directory": request.output_directory,
            "source_connection_string": source_conn_str,
            "target_connection_string": target_conn_str
        })
        
        # Store pipeline result in session
        if result.get("status") == "success":
            # Store individual step results
            pipeline_steps = result.get("pipeline_steps", {})
            if "discovery" in pipeline_steps:
                session_manager.store_discovery_result(session_id, pipeline_steps["discovery"])
            if "ddl_generation" in pipeline_steps:
                session_manager.store_ddl_result(session_id, pipeline_steps["ddl_generation"])
            if "ddl_execution" in pipeline_steps:
                session_manager.store_execution_result(session_id, pipeline_steps["ddl_execution"])
            if "mapping_rules" in pipeline_steps:
                session_manager.store_mapping_result(session_id, pipeline_steps["mapping_rules"])
            if "pyspark_code" in pipeline_steps:
                session_manager.store_pyspark_result(session_id, pipeline_steps["pyspark_code"])
            
            print(f"✅ Pipeline results stored in session {session_id}")
        
        # Return complete response with full output
        return {
            "success": True,
            "session_id": session_id,
            "status": result.get("status", "unknown"),
            "pipeline_summary": result.get("pipeline_summary", {}),
            "message": f"Automated pipeline completed. All results stored in session {session_id}",
            "next_step": f"Use /sessions/{session_id} to view complete results",
            "complete_results": result  # Include full pipeline results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in automated_pipeline: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "message": f"Automated pipeline failed: {str(e)}",
                "details": traceback.format_exc()
            }
        )

# === EXCEPTION HANDLERS ===

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    print(f"❌ Unhandled exception: {exc}")
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error occurred",
            "details": str(exc)
        }
    )

# === MAIN ===

if __name__ == "__main__":
    if platform.system().lower() == "windows":
        port = 8003  # Changed to avoid port conflicts
        host = "127.0.0.1"
    else:
        port = 8000
        host = "0.0.0.0"

    print("🚀 Starting DB2 Migration Tools API Server - Session Based")
    print("=" * 70)
    print(f"🌐 Host: {host}")
    print(f"🔌 Port: {port}")
    print(f"📖 API Documentation: http://{host}:{port}/docs")
    print(f"🔍 Health Check: http://{host}:{port}/health")
    print(f"🗂️  Session Management: http://{host}:{port}/sessions")
    print(f"📋 OpenAPI Spec: http://{host}:{port}/openapi.json")
    print("🎯 Architecture: Session-based with server-side storage")
    print("✨ Key Features:")
    print("   • Lightweight API calls with session IDs")
    print("   • Server-side result caching and storage")
    print("   • No large object passing through WatsonX")
    print("   • Automatic session cleanup")
    print("=" * 70)
    
    uvicorn.run(
        "fastapi_server_session:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )
