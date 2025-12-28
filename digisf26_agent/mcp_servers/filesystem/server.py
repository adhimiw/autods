"""
Filesystem MCP Server

Provides file system operations as MCP tools for the data analyst agent.
Implements read, write, list, and other common file operations.

Author: DIGISF'26 Proof of Concept
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FilesystemServer:
    """
    MCP Server for filesystem operations.

    Provides tools for:
    - Reading files
    - Writing files
    - Listing directories
    - Creating directories
    - Deleting files
    - Getting file information
    """

    def __init__(self, root_path: Optional[str] = None):
        """
        Initialize the filesystem server.

        Args:
            root_path: Optional root path for sandboxing (security)
        """
        self.root_path = Path(root_path) if root_path else None

    def _resolve_path(self, path: str) -> Path:
        """
        Resolve and validate a file path.

        Args:
            path: The path to resolve

        Returns:
            Resolved Path object

        Raises:
            PermissionError: If path is outside allowed directory
        """
        if self.root_path:
            full_path = (self.root_path / path).resolve()
            if not str(full_path).startswith(str(self.root_path.resolve())):
                raise PermissionError(f"Access denied: {path}")
            return full_path
        return Path(path).resolve()

    def read_file(self, path: str, encoding: str = 'utf-8') -> Dict[str, Any]:
        """
        Read a file from the filesystem.

        Args:
            path: Path to the file
            encoding: File encoding to use

        Returns:
            Dictionary with content and metadata
        """
        try:
            full_path = self._resolve_path(path)

            if not full_path.exists():
                return {
                    'success': False,
                    'error': f"File not found: {path}"
                }

            if full_path.is_dir():
                return {
                    'success': False,
                    'error': f"Path is a directory: {path}"
                }

            with open(full_path, 'r', encoding=encoding) as f:
                content = f.read()

            logger.info(f"Read file: {full_path}")

            return {
                'success': True,
                'content': content,
                'path': str(full_path),
                'size': len(content),
                'encoding': encoding
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error reading file: {e}")
            return {'success': False, 'error': str(e)}

    def write_file(
        self,
        path: str,
        content: str,
        encoding: str = 'utf-8',
        mode: str = 'w'
    ) -> Dict[str, Any]:
        """
        Write content to a file.

        Args:
            path: Path to the file
            content: Content to write
            encoding: File encoding
            mode: Write mode ('w' for overwrite, 'a' for append)

        Returns:
            Dictionary with write status
        """
        try:
            full_path = self._resolve_path(path)

            # Create parent directories if needed
            full_path.parent.mkdir(parents=True, exist_ok=True)

            with open(full_path, mode, encoding=encoding) as f:
                f.write(content)

            logger.info(f"Written file: {full_path}")

            return {
                'success': True,
                'path': str(full_path),
                'bytes_written': len(content)
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error writing file: {e}")
            return {'success': False, 'error': str(e)}

    def list_directory(self, path: str = ".") -> Dict[str, Any]:
        """
        List contents of a directory.

        Args:
            path: Path to the directory

        Returns:
            Dictionary with directory entries
        """
        try:
            full_path = self._resolve_path(path)

            if not full_path.exists():
                return {'success': False, 'error': f"Path not found: {path}"}

            if not full_path.is_dir():
                return {'success': False, 'error': f"Path is not a directory: {path}"}

            entries = []
            for entry in full_path.iterdir():
                stat = entry.stat()
                entries.append({
                    'name': entry.name,
                    'type': 'directory' if entry.is_dir() else 'file',
                    'path': str(entry),
                    'size': stat.st_size if entry.is_file() else None,
                    'modified': stat.st_mtime
                })

            # Sort: directories first, then files, alphabetically
            entries.sort(key=lambda x: (x['type'] != 'file', x['name'].lower()))

            logger.info(f"Listed directory: {full_path}")

            return {
                'success': True,
                'path': str(full_path),
                'entries': entries,
                'count': len(entries)
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error listing directory: {e}")
            return {'success': False, 'error': str(e)}

    def create_directory(self, path: str, parents: bool = True) -> Dict[str, Any]:
        """
        Create a directory.

        Args:
            path: Path for the new directory
            parents: Create parent directories if needed

        Returns:
            Dictionary with creation status
        """
        try:
            full_path = self._resolve_path(path)

            if full_path.exists():
                return {'success': False, 'error': f"Path already exists: {path}"}

            if parents:
                full_path.mkdir(parents=True, exist_ok=True)
            else:
                full_path.mkdir()

            logger.info(f"Created directory: {full_path}")

            return {
                'success': True,
                'path': str(full_path)
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error creating directory: {e}")
            return {'success': False, 'error': str(e)}

    def delete_file(self, path: str) -> Dict[str, Any]:
        """
        Delete a file or empty directory.

        Args:
            path: Path to delete

        Returns:
            Dictionary with deletion status
        """
        try:
            full_path = self._resolve_path(path)

            if not full_path.exists():
                return {'success': False, 'error': f"Path not found: {path}"}

            if full_path.is_dir():
                if any(full_path.iterdir()):
                    return {'success': False, 'error': f"Directory not empty: {path}"}
                full_path.rmdir()
            else:
                full_path.unlink()

            logger.info(f"Deleted: {full_path}")

            return {
                'success': True,
                'path': str(full_path)
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error deleting: {e}")
            return {'success': False, 'error': str(e)}

    def get_file_info(self, path: str) -> Dict[str, Any]:
        """
        Get information about a file or directory.

        Args:
            path: Path to the file or directory

        Returns:
            Dictionary with file information
        """
        try:
            full_path = self._resolve_path(path)

            if not full_path.exists():
                return {'success': False, 'error': f"Path not found: {path}"}

            stat = full_path.stat()

            info = {
                'success': True,
                'path': str(full_path),
                'name': full_path.name,
                'type': 'directory' if full_path.is_dir() else 'file',
                'size': stat.st_size,
                'created': stat.st_ctime,
                'modified': stat.st_mtime,
                'accessed': stat.st_atime
            }

            if full_path.is_file():
                info['extension'] = full_path.suffix

            logger.info(f"Got file info: {full_path}")

            return info

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return {'success': False, 'error': str(e)}

    def search_files(
        self,
        path: str = ".",
        pattern: str = "*",
        recursive: bool = True
    ) -> Dict[str, Any]:
        """
        Search for files matching a pattern.

        Args:
            path: Base path for search
            pattern: Glob pattern to match
            recursive: Search recursively

        Returns:
            Dictionary with matching files
        """
        try:
            full_path = self._resolve_path(path)

            if not full_path.exists():
                return {'success': False, 'error': f"Path not found: {path}"}

            # Use glob for pattern matching
            if recursive:
                matches = list(full_path.glob(f"**/{pattern}"))
            else:
                matches = list(full_path.glob(pattern))

            # Filter to only files
            files = [str(m) for m in matches if m.is_file()]

            logger.info(f"Search in {full_path}: found {len(files)} files")

            return {
                'success': True,
                'path': str(full_path),
                'pattern': pattern,
                'files': files,
                'count': len(files)
            }

        except PermissionError as e:
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"Error searching files: {e}")
            return {'success': False, 'error': str(e)}

    def read_csv(
        self,
        path: str,
        delimiter: str = ','
    ) -> Dict[str, Any]:
        """
        Read a CSV file and return as structured data.

        Args:
            path: Path to the CSV file
            delimiter: CSV delimiter character

        Returns:
            Dictionary with CSV data and metadata
        """
        try:
            import csv
            from io import StringIO

            file_result = self.read_file(path)

            if not file_result['success']:
                return file_result

            content = file_result['content']
            reader = csv.DictReader(StringIO(content), delimiter=delimiter)
            rows = list(reader)

            logger.info(f"Read CSV: {path}, {len(rows)} rows")

            return {
                'success': True,
                'path': path,
                'headers': reader.fieldnames if reader.fieldnames else [],
                'row_count': len(rows),
                'data': rows[:100],  # Limit to 100 rows
                'has_more': len(rows) > 100
            }

        except Exception as e:
            logger.error(f"Error reading CSV: {e}")
            return {'success': False, 'error': str(e)}


class MCPProtocolHandler:
    """
    Handles MCP protocol communication.

    Processes JSON-RPC style messages from stdin
    and returns results to stdout.
    """

    def __init__(self):
        self.server = FilesystemServer()
        self.handlers = {
            'read_file': self.server.read_file,
            'write_file': self.server.write_file,
            'list_directory': self.server.list_directory,
            'create_directory': self.server.create_directory,
            'delete_file': self.server.delete_file,
            'get_file_info': self.server.get_file_info,
            'search_files': self.server.search_files,
            'read_csv': self.server.read_csv
        }

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle an MCP request.

        Args:
            request: Request dictionary

        Returns:
            Response dictionary
        """
        method = request.get('method')
        params = request.get('params', {})

        if method not in self.handlers:
            return {
                'type': 'error',
                'error': f"Unknown method: {method}"
            }

        handler = self.handlers[method]

        try:
            # Call handler with keyword arguments
            result = handler(**params)

            return {
                'type': 'response',
                'result': result
            }

        except Exception as e:
            logger.error(f"Handler error: {e}")
            return {
                'type': 'error',
                'error': str(e)
            }

    def run(self):
        """Run the MCP server."""
        logger.info("Filesystem MCP Server starting...")

        try:
            for line in sys.stdin:
                line = line.strip()

                if not line:
                    continue

                try:
                    request = json.loads(line)
                    response = self.handle_request(request)
                    print(json.dumps(response), flush=True)

                except json.JSONDecodeError as e:
                    print(json.dumps({
                        'type': 'error',
                        'error': f"Invalid JSON: {e}"
                    }), flush=True)

        except KeyboardInterrupt:
            logger.info("Server shutting down...")
        except Exception as e:
            logger.error(f"Server error: {e}")


def main():
    """Main entry point."""
    handler = MCPProtocolHandler()
    handler.run()


if __name__ == "__main__":
    main()
