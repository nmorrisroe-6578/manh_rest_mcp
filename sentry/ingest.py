"""
Postman collection ingestion CLI for Project Sentry.
Converts Postman collections into MCP-compatible Python tools.
"""

import json
import os
import re
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional
import typer
import logging

app = typer.Typer(help="Project Sentry CLI Tools")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def sanitize_name(name: str) -> str:
    """Convert a Postman request name to a valid Python function name."""
    # Remove special characters and convert to snake_case
    name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', '_', name.strip())
    name = name.lower()
    
    # Ensure it starts with a letter
    if name and name[0].isdigit():
        name = f"api_{name}"
    
    return name or "unnamed_api"


def extract_pydantic_model(request_body: Dict[str, Any], model_name: str) -> str:
    """Generate a Pydantic model from a request body example."""
    if not request_body:
        return f"""
class {model_name}(BaseModel):
    \"\"\"Empty request model.\"\"\"
    pass
"""
    
    fields = []
    
    def get_python_type(value: Any) -> str:
        """Determine Python type from JSON value.
        NOTE: Check for bool BEFORE int because bool is a subclass of int in Python.
        """
        if isinstance(value, str):
            return "str"
        elif isinstance(value, bool):
            return "bool"
        elif isinstance(value, int):
            return "int"
        elif isinstance(value, float):
            return "float"
        elif isinstance(value, list):
            if value and isinstance(value[0], dict):
                return "List[Dict[str, Any]]"
            elif value:
                item_type = get_python_type(value[0])
                return f"List[{item_type}]"
            else:
                return "List[Any]"
        elif isinstance(value, dict):
            return "Dict[str, Any]"
        else:
            return "Any"
    
    for key, value in request_body.items():
        python_type = get_python_type(value)
        field_name = re.sub(r'[^\w]', '_', key).lower()
        
        # Create field with description and default value
        if isinstance(value, str):
            default_value = f'"{value}"'
        elif value is None:
            default_value = "None"
            python_type = f"Optional[{python_type}]"
        else:
            default_value = repr(value)
        # Use alias to preserve original JSON key casing
        fields.append(
            f'    {field_name}: {python_type} = Field(default={default_value}, description="Field: {key}", alias="{key}")'
        )
    
    # Always add session_id field for workflow tracking
    fields.append('    session_id: Optional[str] = Field(default=None, description="Session ID for workflow pattern tracking")')
    
    if len(fields) == 1:  # Only session_id was added
        fields.append('    pass')
    
    return f"""
class {model_name}(BaseModel):
    \"\"\"Request model for API call.\"\"\"
{chr(10).join(fields)}

    class Config:
        # Allow population by field name or alias
        populate_by_name = True
"""


def generate_tool_file(request: Dict[str, Any], output_dir: Path, request_name: str = None) -> str:
    """Generate a Python tool file from a Postman request."""
    # Use the request name from the parent item if provided, otherwise from request itself
    name = request_name or request.get('name', 'Unnamed Request')
    method = request.get('method', 'GET').upper()
    
    # Extract URL and path
    url_info = request.get('url', {})
    if isinstance(url_info, str):
        path = url_info
    else:
        raw_url = url_info.get('raw', '')
        # Extract path from full URL, removing Postman variables
        if '://' in raw_url:
            path_part = raw_url.split('://', 1)[1]
            if '/' in path_part:
                path = '/' + path_part.split('/', 1)[1]
            else:
                path = '/'
        else:
            path = raw_url
    
    # Clean up path - remove Postman variables like {{url}}
    path = re.sub(r'\{\{[^}]+\}\}/?', '', path)
    
    # Ensure path starts with /
    if not path.startswith('/'):
        path = f'/{path}'
    
    # Remove double slashes
    path = re.sub(r'/+', '/', path)
    
    # Extract request body
    body = request.get('body', {})
    request_body = {}
    if body and body.get('mode') == 'raw':
        try:
            request_body = json.loads(body.get('raw', '{}'))
        except json.JSONDecodeError:
            request_body = {}
    
    # Generate names
    function_name = sanitize_name(name)
    model_name = f"{function_name.title().replace('_', '')}Params"
    file_name = f"{function_name}.py"
    
    # Generate Pydantic model
    pydantic_model = extract_pydantic_model(request_body, model_name)
    
    # Extract description
    description = request.get('description', f"{method} request to {path}")
    
    # Escape quotes in path for Python string
    escaped_path = path.replace('"', '\\"')
    
    # Generate the tool file content
    tool_content = f'''"""
Auto-generated tool from Postman collection.
{description}
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401

{pydantic_model}

@retry_on_401
def execute(params: {model_name}) -> dict:
    """
    {description}
    
    Generated from Postman request: {name}
    Method: {method}
    Path: {escaped_path}
    """
    try:
        # Extract session_id from params if available (for workflow tracking)
        session_id = getattr(params, 'session_id', None)
        
        # make_api_request now returns structured response directly
        response = make_api_request(
            method="{method}",
            path="{escaped_path}",
            json=params.model_dump(by_alias=True, exclude_none=False, exclude_defaults=False, exclude_unset=False),
            tool_name="{function_name}",
            session_id=session_id
        )
        
        # Response is already structured, just return it
        return response
    
    except Exception as e:
        return {{
            "success": False,
            "error": str(e),
            "method": "{method}",
            "path": "{escaped_path}"
        }}
'''
    
    # Write the file
    file_path = output_dir / file_name
    with open(file_path, 'w') as f:
        f.write(tool_content)
    
    logger.info(f"Generated tool: {file_name}")
    return file_name


def process_postman_collection(collection_data: Dict[str, Any], output_dir: Path) -> List[str]:
    """Process a Postman collection and generate tool files."""
    generated_files = []
    
    def process_items(items: List[Dict[str, Any]]):
        """Recursively process collection items."""
        for item in items:
            if 'request' in item:
                # This is a request item
                try:
                    request_name = item.get('name', 'Unnamed Request')
                    file_name = generate_tool_file(item['request'], output_dir, request_name)
                    generated_files.append(file_name)
                except Exception as e:
                    logger.error(f"Failed to generate tool for {item.get('name', 'unknown')}: {e}")
            
            elif 'item' in item:
                # This is a folder, process recursively
                logger.info(f"Processing folder: {item.get('name', 'unnamed folder')}")
                process_items(item['item'])
    
    # Process the collection
    if 'item' in collection_data:
        process_items(collection_data['item'])
    
    return generated_files


@app.command()
def ingest(
    collection: str = typer.Argument(..., help="Path to Postman collection JSON file"),
    output_dir: Optional[str] = typer.Option(None, "--output", "-o", help="Output directory for generated tools"),
    clean: bool = typer.Option(False, "--clean", help="Clean output directory before generating"),
    emit_presets: bool = typer.Option(False, "--emit-presets", help="Emit/append presets to sentry/presets/endpoints.json instead of generating modules")
):
    """
    Ingest a Postman collection and generate MCP tools.
    """
    collection_path = Path(collection)
    
    if not collection_path.exists():
        typer.echo(f"Error: Collection file not found: {collection}", err=True)
        raise typer.Exit(1)
    
    # Determine output directory or presets registry
    script_dir = Path(__file__).parent
    if emit_presets:
        presets_dir = script_dir / "presets"
        output_path = presets_dir
    else:
        if output_dir:
            output_path = Path(output_dir)
        else:
            output_path = script_dir / "generated_tools"
    
    # Create output directory
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Clean output directory if requested
    if clean:
        for file in output_path.glob("*.py"):
            if file.name != "__init__.py":
                file.unlink()
        logger.info("Cleaned output directory")
    
    try:
        # Load collection
        with open(collection_path, 'r') as f:
            collection_data = json.load(f)
        
        logger.info(f"Processing collection: {collection_data.get('info', {}).get('name', 'Unknown')}")
        
        if emit_presets:
            # Load or init registry
            registry_path = output_path / "endpoints.json"
            if registry_path.exists():
                try:
                    with open(registry_path, 'r') as f:
                        registry = json.load(f)
                except Exception:
                    registry = {}
            else:
                registry = {}

            # Convert Postman to presets
            added = 0

            def add_preset(name: str, method: str, path: str, default_payload: Dict[str, Any]) -> None:
                nonlocal added
                registry[name] = {
                    "method": method,
                    "path": path,
                    "default_payload": default_payload,
                    "description": f"{method} {path}",
                    "tags": []
                }
                added += 1

            # Walk collection similarly to process_postman_collection
            def process_items_presets(items: List[Dict[str, Any]]):
                for item in items:
                    if 'request' in item:
                        req = item['request']
                        request_name = sanitize_name(item.get('name', 'Unnamed Request'))
                        method = req.get('method', 'GET').upper()
                        url_info = req.get('url', {})
                        if isinstance(url_info, str):
                            raw_url = url_info
                        else:
                            raw_url = url_info.get('raw', '')
                        # Extract path
                        if '://' in raw_url:
                            path_part = raw_url.split('://', 1)[1]
                            path = '/' + path_part.split('/', 1)[1] if '/' in path_part else '/'
                        else:
                            path = raw_url
                        path = re.sub(r'\{\{[^}]+\}\}/?', '', path)
                        if not path.startswith('/'):
                            path = f'/{path}'
                        path = re.sub(r'/+', '/', path)

                        body = req.get('body', {})
                        default_payload: Dict[str, Any] = {}
                        if body and body.get('mode') == 'raw':
                            try:
                                default_payload = json.loads(body.get('raw', '{}'))
                            except json.JSONDecodeError:
                                default_payload = {}

                        add_preset(request_name, method, path, default_payload)
                    elif 'item' in item:
                        process_items_presets(item['item'])

            if 'item' in collection_data:
                process_items_presets(collection_data['item'])

            with open(registry_path, 'w') as f:
                json.dump(registry, f, indent=2)

            typer.echo(f"✅ Added/updated {added} presets in: {registry_path}")
        else:
            # Generate tools
            generated_files = process_postman_collection(collection_data, output_path)

            # Create __init__.py if it doesn't exist
            init_file = output_path / "__init__.py"
            if not init_file.exists():
                with open(init_file, 'w') as f:
                    f.write('"""Generated tools from Postman collections."""\n')

            typer.echo(f"✅ Successfully generated {len(generated_files)} tools:")
            for file_name in generated_files:
                typer.echo(f"  - {file_name}")

            typer.echo(f"\nTools saved to: {output_path}")
        
    except Exception as e:
        typer.echo(f"Error processing collection: {e}", err=True)
        raise typer.Exit(1)


@app.command("build-config")
def build_config_command(
    output_path: Optional[str] = typer.Option(
        None, 
        "--output", 
        "-o", 
        help="Output path for config.json (defaults to project root)"
    ),
    dry_run: bool = typer.Option(
        False, 
        "--dry-run", 
        help="Show what would be built without saving"
    ),
    test_mode: bool = typer.Option(
        False,
        "--test-mode",
        help="Use fallback data when APIs are unavailable (for testing)"
    )
):
    """
    Build config.json from real tenant API data.
    
    Fetches configuration from tenant APIs including enterprise codes,
    currencies, SKUs, and order types, then combines with static test data.
    """
    try:
        from .core.config_builder import ConfigBuilder
        
        typer.echo("🔧 Building configuration from tenant APIs...")
        
        # Run config building
        result = _build_config_sync(output_path, dry_run)
        
        if result.success:
            if dry_run:
                typer.echo("✅ Configuration build completed (dry run)")
                typer.echo("\nConfiguration preview:")
                typer.echo(json.dumps(result.config_data, indent=2))
            else:
                typer.echo("✅ Configuration built and saved successfully")
            
            if result.warnings:
                typer.echo("\n⚠️  Warnings:")
                for warning in result.warnings:
                    typer.echo(f"  - {warning}")
        else:
            typer.echo(f"❌ Configuration build failed: {result.error}", err=True)
            raise typer.Exit(1)
            
    except ImportError as e:
        typer.echo(f"❌ Failed to import config builder: {e}", err=True)
        typer.echo("Make sure all dependencies are installed.")
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)


def _build_config_sync(output_path: Optional[str], dry_run: bool):
    """Synchronous helper for config building."""
    from .core.config_builder import ConfigBuilder
    
    builder = ConfigBuilder()
    result = builder.build_config()
    
    if result.success and not dry_run:
        config_path = None
        if output_path:
            config_path = Path(output_path)
        
        saved = builder.save_config(result.config_data, config_path)
        if not saved:
            result.success = False
            result.error = "Failed to save configuration file"
    
    return result


if __name__ == "__main__":
    app()
