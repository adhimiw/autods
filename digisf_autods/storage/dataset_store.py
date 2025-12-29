"""
Dataset Store
=============
Manages uploaded datasets with metadata extraction and validation.

Author: MiniMax Agent
Version: 1.0.0
"""

import hashlib
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import pandas as pd

logger = logging.getLogger(__name__)


class DatasetStore:
    """
    Manages uploaded datasets with comprehensive metadata.
    
    Features:
    - File upload handling with validation
    - Automatic metadata extraction
    - Data profiling and statistics
    - Dataset versioning
    """
    
    SUPPORTED_FORMATS = ['csv', 'xlsx', 'parquet', 'json']
    MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB
    
    def __init__(self, storage_directory: Optional[str] = None):
        """
        Initialize the dataset store.
        
        Args:
            storage_directory: Directory to store uploaded files
        """
        if storage_directory is None:
            base_dir = Path(__file__).parent.parent.parent
            storage_directory = str(base_dir / "data" / "uploads")
        
        self.storage_directory = Path(storage_directory)
        os.makedirs(self.storage_directory, exist_ok=True)
        
        # In-memory index of datasets
        self._index: Dict[str, Dict[str, Any]] = {}
        
        # Load existing index
        self._load_index()
        
        logger.info(f"DatasetStore initialized at: {storage_directory}")
    
    def _get_index_file(self) -> Path:
        """Get the path to the dataset index file."""
        return self.storage_directory / "index.json"
    
    def _load_index(self):
        """Load the dataset index from disk."""
        index_file = self._get_index_file()
        if index_file.exists():
            try:
                import json
                with open(index_file, 'r') as f:
                    self._index = json.load(f)
                logger.info(f"Loaded {len(self._index)} datasets from index")
            except Exception as e:
                logger.error(f"Failed to load index: {e}")
                self._index = {}
    
    def _save_index(self):
        """Save the dataset index to disk."""
        index_file = self._get_index_file()
        try:
            import json
            with open(index_file, 'w') as f:
                json.dump(self._index, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save index: {e}")
    
    def _compute_checksum(self, file_path: Path) -> str:
        """Compute MD5 checksum of a file."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _extract_metadata(
        self,
        file_path: Path,
        df: pd.DataFrame
    ) -> Dict[str, Any]:
        """Extract comprehensive metadata from a dataframe."""
        metadata = {}
        
        # Basic info
        metadata['rows'] = len(df)
        metadata['columns'] = len(df.columns)
        metadata['column_names'] = list(df.columns)
        metadata['dtypes'] = {col: str(dtype) for col, dtype in df.dtypes.items()}
        
        # Missing values
        missing = df.isnull().sum()
        metadata['missing_values'] = {
            col: int(count) for col, count in missing.items()
        }
        metadata['total_missing'] = int(missing.sum())
        metadata['missing_percentage'] = round(
            (missing.sum() / (len(df) * len(df.columns))) * 100, 2
        )
        
        # Numeric columns stats
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        metadata['numeric_columns'] = numeric_cols
        metadata['categorical_columns'] = [
            col for col in df.columns 
            if col not in numeric_cols
        ]
        
        if numeric_cols:
            stats = df[numeric_cols].describe()
            metadata['numeric_stats'] = {
                col: {
                    'mean': float(stats.loc['mean', col]) if 'mean' in stats.index else None,
                    'std': float(stats.loc['std', col]) if 'std' in stats.index else None,
                    'min': float(stats.loc['min', col]) if 'min' in stats.index else None,
                    'max': float(stats.loc['max', col]) if 'max' in stats.index else None,
                    'median': float(stats.loc['50%', col]) if '50%' in stats.index else None
                }
                for col in numeric_cols
            }
        
        # Unique values for categorical columns
        metadata['unique_values'] = {
            col: int(df[col].nunique()) 
            for col in df.columns 
            if df[col].dtype == 'object'
        }
        
        # Sample data
        metadata['sample_rows'] = df.head(5).to_dict(orient='records')
        
        # File info
        metadata['file_size'] = file_path.stat().st_size
        metadata['file_format'] = file_path.suffix.lower().lstrip('.')
        
        return metadata
    
    def upload(
        self,
        file_path: str,
        original_name: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload and index a new dataset.
        
        Args:
            file_path: Path to the uploaded file
            original_name: Original filename (if different)
            session_id: Session that uploaded the file
        
        Returns:
            Dataset metadata
        """
        source_path = Path(file_path)
        
        if not source_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Check file size
        file_size = source_path.stat().st_size
        if file_size > self.MAX_FILE_SIZE:
            raise ValueError(
                f"File too large ({file_size / 1024 / 1024:.1f}MB). "
                f"Maximum size is {self.MAX_FILE_SIZE / 1024 / 1024:.0f}MB"
            )
        
        # Check file format
        format_suffix = source_path.suffix.lower().lstrip('.')
        if format_suffix not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported format: {format_suffix}. "
                f"Supported formats: {', '.join(self.SUPPORTED_FORMATS)}"
            )
        
        # Generate dataset ID
        dataset_id = str(uuid4())
        
        # Compute checksum
        checksum = self._compute_checksum(source_path)
        
        # Check for duplicates
        for existing_id, existing in self._index.items():
            if existing.get('checksum') == checksum:
                logger.info(f"Duplicate dataset detected: {existing_id}")
                existing['upload_count'] = existing.get('upload_count', 0) + 1
                self._save_index()
                return existing
        
        # Generate storage path
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        storage_name = f"{timestamp}_{dataset_id[:8]}.{format_suffix}"
        storage_path = self.storage_directory / storage_name
        
        # Copy file to storage
        import shutil
        shutil.copy2(source_path, storage_path)
        
        # Load dataframe for metadata
        try:
            if format_suffix == 'csv':
                df = pd.read_csv(storage_path)
            elif format_suffix == 'xlsx':
                df = pd.read_excel(storage_path)
            elif format_suffix == 'parquet':
                df = pd.read_parquet(storage_path)
            elif format_suffix == 'json':
                df = pd.read_json(storage_path)
            else:
                raise ValueError(f"Unsupported format: {format_suffix}")
        except Exception as e:
            # Clean up on failure
            if storage_path.exists():
                storage_path.unlink()
            raise ValueError(f"Failed to read file: {e}")
        
        # Extract metadata
        metadata = self._extract_metadata(storage_path, df)
        
        # Build dataset record
        dataset_record = {
            'id': dataset_id,
            'name': original_name or source_path.stem,
            'storage_path': str(storage_path),
            'checksum': checksum,
            'uploaded_at': datetime.now().isoformat(),
            'session_id': session_id,
            'upload_count': 1,
            **metadata
        }
        
        # Index dataset
        self._index[dataset_id] = dataset_record
        self._save_index()
        
        logger.info(f"Uploaded dataset: {dataset_id} ({dataset_record['name']})")
        return dataset_record
    
    def get(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Get dataset metadata by ID."""
        return self._index.get(dataset_id)
    
    def get_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get dataset metadata by name."""
        for dataset in self._index.values():
            if dataset.get('name') == name:
                return dataset
        return None
    
    def load_dataframe(self, dataset_id: str) -> Optional[pd.DataFrame]:
        """Load a dataset as pandas DataFrame."""
        dataset = self.get(dataset_id)
        if dataset is None:
            return None
        
        storage_path = dataset['storage_path']
        format_suffix = dataset.get('file_format', 'csv')
        
        try:
            if format_suffix == 'csv':
                return pd.read_csv(storage_path)
            elif format_suffix == 'xlsx':
                return pd.read_excel(storage_path)
            elif format_suffix == 'parquet':
                return pd.read_parquet(storage_path)
            elif format_suffix == 'json':
                return pd.read_json(storage_path)
        except Exception as e:
            logger.error(f"Failed to load dataframe: {e}")
            return None
    
    def list_datasets(
        self,
        session_id: Optional[str] = None,
        search_term: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        List all datasets, optionally filtered.
        
        Args:
            session_id: Filter by session
            search_term: Search in dataset names
        
        Returns:
            List of dataset metadata
        """
        datasets = list(self._index.values())
        
        # Sort by upload time (newest first)
        datasets.sort(key=lambda x: x.get('uploaded_at', ''), reverse=True)
        
        # Filter by session
        if session_id:
            datasets = [d for d in datasets if d.get('session_id') == session_id]
        
        # Filter by search term
        if search_term:
            search_lower = search_term.lower()
            datasets = [
                d for d in datasets 
                if search_lower in d.get('name', '').lower()
            ]
        
        return datasets
    
    def delete(self, dataset_id: str) -> bool:
        """Delete a dataset."""
        dataset = self._index.get(dataset_id)
        if dataset is None:
            return False
        
        # Remove file
        storage_path = dataset.get('storage_path')
        if storage_path and Path(storage_path).exists():
            Path(storage_path).unlink()
        
        # Remove from index
        del self._index[dataset_id]
        self._save_index()
        
        logger.info(f"Deleted dataset: {dataset_id}")
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        """Get overall statistics."""
        datasets = list(self._index.values())
        
        total_size = sum(d.get('file_size', 0) for d in datasets)
        total_rows = sum(d.get('rows', 0) for d in datasets)
        total_columns = sum(d.get('columns', 0) for d in datasets)
        
        return {
            'total_datasets': len(datasets),
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / 1024 / 1024, 2),
            'total_rows': total_rows,
            'total_columns': total_columns,
            'avg_rows_per_dataset': round(total_rows / max(len(datasets), 1), 2),
            'formats': self._get_format_distribution()
        }
    
    def _get_format_distribution(self) -> Dict[str, int]:
        """Get distribution of file formats."""
        formats = {}
        for dataset in self._index.values():
            fmt = dataset.get('file_format', 'unknown')
            formats[fmt] = formats.get(fmt, 0) + 1
        return formats
