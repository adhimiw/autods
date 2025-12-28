"""
RAG (Retrieval-Augmented Generation) Engine with ChromaDB

This module implements the vector storage and retrieval system using ChromaDB.
It handles document ingestion, chunking, embedding generation, and similarity
search for the data analyst agent.

Author: DIGISF'26 Proof of Concept
"""

import hashlib
import json
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class DocumentType(Enum):
    """Classification of document types for specialized processing."""
    CSV = "csv"
    JSON = "json"
    TEXT = "text"
    MARKDOWN = "markdown"
    PDF = "pdf"
    CODE = "code"
    PYTHON = "python"
    SQL = "sql"


@dataclass
class DocumentChunk:
    """
    Represents a chunk of a document for vector storage.

    Each chunk contains the text content, metadata for retrieval,
    and embedding vector for similarity search.

    Attributes:
        chunk_id: Unique identifier for this chunk
        document_id: ID of the source document
        content: The actual text content
        metadata: Additional metadata (source, page, section, etc.)
        embedding: The embedding vector (stored externally in ChromaDB)
        start_char: Starting character position in original document
        end_char: Ending character position in original document
    """
    chunk_id: str
    document_id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None
    start_char: int = 0
    end_char: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary for serialization."""
        return {
            'chunk_id': self.chunk_id,
            'document_id': self.document_id,
            'content': self.content,
            'metadata': self.metadata,
            'embedding': self.embedding,
            'start_char': self.start_char,
            'end_char': self.end_char
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DocumentChunk':
        """Create chunk from dictionary."""
        return cls(
            chunk_id=data['chunk_id'],
            document_id=data['document_id'],
            content=data['content'],
            metadata=data.get('metadata', {}),
            embedding=data.get('embedding'),
            start_char=data.get('start_char', 0),
            end_char=data.get('end_char', 0)
        )


@dataclass
class Document:
    """
    Represents a document in the knowledge base.

    Attributes:
        document_id: Unique identifier for the document
        document_type: Classification of the document type
        source_path: Original file path or URL
        title: Human-readable title
        chunks: List of document chunks
        metadata: Additional document metadata
        created_at: Timestamp when document was added
        updated_at: Timestamp when document was last updated
    """
    document_id: str
    document_type: DocumentType
    source_path: str
    title: str
    chunks: List[DocumentChunk] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=lambda: __import__('time').time())
    updated_at: float = field(default_factory=lambda: __import__('time').time())

    def add_chunk(self, chunk: DocumentChunk) -> None:
        """Add a chunk to the document."""
        self.chunks.append(chunk)
        self.updated_at = __import__('time').time()

    def to_dict(self) -> Dict[str, Any]:
        """Convert document to dictionary."""
        return {
            'document_id': self.document_id,
            'document_type': self.document_type.value,
            'source_path': self.source_path,
            'title': self.title,
            'metadata': self.metadata,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'chunk_count': len(self.chunks)
        }


class TextChunker:
    """
    Handles text chunking with multiple strategies.

    Provides different chunking algorithms for various document types
    and use cases. Supports sentence-based, paragraph-based, and
    token-based chunking.

    Attributes:
        chunk_size: Target size of each chunk in characters
        chunk_overlap: Overlap between chunks in characters
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ):
        """
        Initialize the text chunker.

        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(
        self,
        text: str,
        document_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """
        Split text into overlapping chunks.

        Uses a sliding window approach with configurable overlap
        to ensure context continuity between chunks.

        Args:
            text: The text to chunk
            document_id: ID of the source document
            metadata: Additional metadata to attach to chunks

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        start = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))

            # Try to break at a sentence boundary
            if end < len(text):
                # Look for sentence endings
                for i in range(end - 1, max(end - 200, start), -1):
                    if text[i] in '.!?':
                        end = i + 1
                        break
                else:
                    # No sentence boundary found, break at chunk size
                    pass

            content = text[start:end].strip()

            if content:
                chunk = DocumentChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document_id,
                    content=content,
                    metadata=metadata or {},
                    start_char=start,
                    end_char=end
                )
                chunks.append(chunk)

            # Move start position with overlap
            start = end - self.chunk_overlap

            # Ensure we make progress
            if start >= end:
                start = end

        return chunks

    def chunk_by_paragraphs(
        self,
        text: str,
        document_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """
        Split text by paragraphs.

        Better for documents with clear paragraph structure.

        Args:
            text: The text to chunk
            document_id: ID of the source document
            metadata: Additional metadata to attach to chunks

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        paragraphs = text.split('\n\n')

        current_chunk = ""
        current_size = 0

        for i, para in enumerate(paragraphs):
            para = para.strip()
            if not para:
                continue

            # Check if adding this paragraph would exceed chunk size
            if current_size + len(para) > self.chunk_size and current_chunk:
                chunk = DocumentChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document_id,
                    content=current_chunk.strip(),
                    metadata={**(metadata or {}), 'paragraph_index': i},
                    start_char=0,
                    end_char=len(current_chunk)
                )
                chunks.append(chunk)
                current_chunk = para
                current_size = len(para)
            else:
                if current_chunk:
                    current_chunk += '\n\n'
                    current_size += 2
                current_chunk += para
                current_size += len(para)

        # Add remaining content
        if current_chunk.strip():
            chunk = DocumentChunk(
                chunk_id=str(uuid.uuid4()),
                document_id=document_id,
                content=current_chunk.strip(),
                metadata={**(metadata or {}), 'paragraph_index': len(paragraphs)},
                start_char=0,
                end_char=len(current_chunk)
            )
            chunks.append(chunk)

        return chunks


class EmbeddingGenerator:
    """
    Generates embeddings for text chunks.

    This class provides a unified interface for embedding generation.
    In production, this would use the Mistral embedding API.
    For development, it provides a fallback using TF-IDF or simple hashing.

    Attributes:
        model_name: Name of the embedding model to use
        api_key: API key for the embedding service
    """

    def __init__(
        self,
        model_name: str = "mistral-embed",
        api_key: Optional[str] = None
    ):
        """
        Initialize the embedding generator.

        Args:
            model_name: Name of the embedding model
            api_key: API key for the embedding service
        """
        self.model_name = model_name
        self.api_key = api_key
        self._client = None

    def _init_client(self) -> None:
        """Initialize the embedding client."""
        if self.api_key and not self._client:
            try:
                from mistralai import MistralClient
                self._client = MistralClient(api_key=self.api_key)
            except ImportError:
                logger.warning("Mistral SDK not available, using fallback embeddings")

    def generate(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embedding vectors
        """
        self._init_client()

        if self._client:
            try:
                embeddings = self._client.embeddings(
                    model=self.model_name,
                    inputs=texts
                )
                return [e.embedding for e in embeddings]
            except Exception as e:
                logger.error(f"Embedding API error: {e}")

        # Fallback to simple TF-IDF like embeddings
        return self._generate_fallback_embeddings(texts)

    def _generate_fallback_embeddings(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Generate simple fallback embeddings.

        Uses word frequency vectors as a simple embedding substitute.
        Not suitable for production but useful for development.

        Args:
            texts: List of texts to embed

        Returns:
            List of simple embedding vectors
        """
        # Build vocabulary from all texts
        vocabulary = set()
        for text in texts:
            vocabulary.update(text.lower().split())

        vocabulary = sorted(list(vocabulary))
        vocab_index = {word: i for i, word in enumerate(vocabulary)}

        embeddings = []
        for text in texts:
            words = text.lower().split()
            vector = [0.0] * len(vocabulary)

            for word in words:
                if word in vocab_index:
                    vector[vocab_index[word]] += 1.0

            # Normalize the vector
            magnitude = sum(v**2 for v in vector) ** 0.5
            if magnitude > 0:
                vector = [v / magnitude for v in vector]

            embeddings.append(vector)

        return embeddings


class ChromaManager:
    """
    Manages ChromaDB vector store operations.

    Provides a high-level interface for:
    - Adding documents and their embeddings
    - Similarity search
    - Collection management
    - Metadata filtering

    Attributes:
        persist_directory: Directory for persistent storage
        collection_name: Name of the ChromaDB collection
        embedding_generator: Generator for text embeddings
    """

    def __init__(
        self,
        persist_directory: str = "./chroma_db",
        collection_name: str = "digisf_agent_knowledge",
        embedding_generator: Optional[EmbeddingGenerator] = None
    ):
        """
        Initialize the ChromaDB manager.

        Args:
            persist_directory: Directory for persistent storage
            collection_name: Name of the ChromaDB collection
            embedding_generator: Generator for text embeddings
        """
        self.persist_directory = Path(persist_directory)
        self.collection_name = collection_name
        self.embedding_generator = embedding_generator or EmbeddingGenerator()
        self._client = None
        self._collection = None

    def _init_chroma(self) -> None:
        """Initialize ChromaDB client and collection."""
        if self._client is not None:
            return

        try:
            import chromadb
            from chromadb.config import Settings

            self._client = chromadb.PersistentClient(
                path=str(self.persist_directory),
                settings=Settings(anonymized_telemetry=False)
            )

            # Get or create collection
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "DIGISF'26 Data Intelligence Agent Knowledge Base"}
            )

            logger.info(f"Initialized ChromaDB at {self.persist_directory}")

        except ImportError:
            logger.error("ChromaDB not installed. Run: pip install chromadb")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def add_document(
        self,
        document: Document,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add a document to the vector store.

        Chunks the document, generates embeddings, and stores in ChromaDB.

        Args:
            document: Document to add
            metadata: Additional metadata for all chunks

        Returns:
            Summary of the addition operation
        """
        self._init_chroma()

        # Chunk the document
        chunker = TextChunker()
        if document.document_type == DocumentType.CSV:
            # CSV documents are handled differently
            chunks = self._chunk_csv(document)
        elif document.document_type == DocumentType.JSON:
            chunks = self._chunk_json(document)
        else:
            full_text = document.metadata.get('raw_text', document.source_path)
            chunks = chunker.chunk_text(
                full_text,
                document.document_id,
                {**(metadata or {}), 'title': document.title}
            )

        # Generate embeddings for all chunks
        texts = [chunk.content for chunk in chunks]
        embeddings = self.embedding_generator.generate(texts)

        # Add to ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        metadatas = [
            {
                'document_id': chunk.document_id,
                'document_title': document.title,
                'document_type': document.document_type.value,
                'source_path': document.source_path,
                **chunk.metadata
            }
            for chunk in chunks
        ]

        self._collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas
        )

        logger.info(f"Added document {document.document_id} with {len(chunks)} chunks")

        return {
            'document_id': document.document_id,
            'chunks_added': len(chunks),
            'status': 'success'
        }

    def _chunk_csv(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk a CSV document by rows.

        Args:
            document: CSV document to chunk

        Returns:
            List of DocumentChunk objects
        """
        import pandas as pd
        import json

        chunks = []

        try:
            df = pd.read_csv(document.source_path)

            # Create summary chunk
            summary = f"""
            CSV Document: {document.title}
            Columns: {', '.join(df.columns)}
            Total Rows: {len(df)}
            Data Types:
            {df.dtypes.to_string()}
            """.strip()

            chunks.append(DocumentChunk(
                chunk_id=str(uuid.uuid4()),
                document_id=document.document_id,
                content=summary,
                metadata={'chunk_type': 'schema_summary'}
            ))

            # Add row samples as chunks
            sample_size = min(100, len(df))
            sample_df = df.sample(n=sample_size) if sample_size < len(df) else df

            for idx, row in sample_df.iterrows():
                row_content = json.dumps(row.to_dict(), default=str)
                chunks.append(DocumentChunk(
                    chunk_id=str(uuid.uuid4()),
                    document_id=document.document_id,
                    content=f"Row {idx}: {row_content}",
                    metadata={'chunk_type': 'data_row', 'row_index': int(idx)}
                ))

        except Exception as e:
            logger.error(f"Error chunking CSV: {e}")
            # Fallback to simple text chunking
            chunker = TextChunker()
            chunks = chunker.chunk_text(
                document.metadata.get('raw_text', ''),
                document.document_id
            )

        return chunks

    def _chunk_json(self, document: Document) -> List[DocumentChunk]:
        """
        Chunk a JSON document.

        Args:
            document: JSON document to chunk

        Returns:
            List of DocumentChunk objects
        """
        import json

        chunks = []

        try:
            with open(document.source_path, 'r') as f:
                data = json.load(f)

            # Convert to readable string
            content = json.dumps(data, indent=2, default=str)

            # Use standard chunker
            chunker = TextChunker()
            chunks = chunker.chunk_text(
                content,
                document.document_id,
                metadata={'chunk_type': 'json_content'}
            )

        except Exception as e:
            logger.error(f"Error chunking JSON: {e}")

        return chunks

    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Search for relevant documents.

        Performs similarity search on the vector store and returns
        the most relevant chunks.

        Args:
            query: Search query
            n_results: Number of results to return
            filter_metadata: Metadata filters to apply

        Returns:
            Search results with documents and scores
        """
        self._init_chroma()

        # Generate query embedding
        query_embedding = self.embedding_generator.generate([query])[0]

        # Search ChromaDB
        where = None
        if filter_metadata:
            # Convert metadata filters to ChromaDB format
            where = {}
            for key, value in filter_metadata.items():
                where[key] = value

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=['documents', 'metadatas', 'distances']
        )

        # Format results
        formatted_results = {
            'query': query,
            'results': []
        }

        for i in range(len(results['ids'][0])):
            formatted_results['results'].append({
                'id': results['ids'][0][i],
                'document': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'similarity_score': 1.0 - results['distances'][0][i] if 'distances' in results else None
            })

        return formatted_results

    def search_by_document(
        self,
        query: str,
        document_id: str,
        n_results: int = 5
    ) -> Dict[str, Any]:
        """
        Search within a specific document.

        Args:
            query: Search query
            document_id: ID of the document to search
            n_results: Number of results to return

        Returns:
            Search results from the specified document
        """
        return self.search(query, n_results, {'document_id': document_id})

    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document and its chunks from the vector store.

        Args:
            document_id: ID of the document to delete

        Returns:
            True if deletion was successful
        """
        self._init_chroma()

        try:
            self._collection.delete(where={'document_id': document_id})
            logger.info(f"Deleted document {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            return False

    def list_documents(self) -> List[Dict[str, Any]]:
        """
        List all documents in the knowledge base.

        Returns:
            List of document metadata dictionaries
        """
        self._init_chroma()

        # Get all unique document IDs
        results = self._collection.get(include=['metadatas'])

        document_ids = set()
        documents = []

        for metadata in results['metadatas']:
            if metadata['document_id'] not in document_ids:
                document_ids.add(metadata['document_id'])
                documents.append({
                    'document_id': metadata['document_id'],
                    'title': metadata['document_title'],
                    'type': metadata['document_type'],
                    'source_path': metadata['source_path']
                })

        return documents

    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the collection.

        Returns:
            Dictionary with collection statistics
        """
        self._init_chroma()

        count = self._collection.count()
        documents = self.list_documents()

        return {
            'total_chunks': count,
            'total_documents': len(documents),
            'collection_name': self.collection_name,
            'persist_directory': str(self.persist_directory)
        }

    def clear_collection(self) -> None:
        """Clear all documents from the collection."""
        self._init_chroma()

        self._client.delete_collection(self.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "DIGISF'26 Data Intelligence Agent Knowledge Base"}
        )

        logger.info("Cleared ChromaDB collection")
