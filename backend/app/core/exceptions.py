"""
Custom exceptions for the Legal RAG system.
Provides consistent error handling across the application.
"""

from typing import Any


class LegalRAGException(Exception):
    """Base exception for all Legal RAG errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


# Authentication Exceptions
class AuthenticationError(LegalRAGException):
    """Raised when authentication fails."""
    pass


class InvalidCredentialsError(AuthenticationError):
    """Raised when login credentials are invalid."""
    
    def __init__(self):
        super().__init__("Invalid email or password")


class UserNotFoundError(AuthenticationError):
    """Raised when a user is not found."""
    
    def __init__(self, user_id: str | None = None):
        message = f"User not found: {user_id}" if user_id else "User not found"
        super().__init__(message)


class UserAlreadyExistsError(AuthenticationError):
    """Raised when attempting to create a user that already exists."""
    
    def __init__(self, email: str):
        super().__init__(f"User already exists with email: {email}")


# Document Exceptions
class DocumentError(LegalRAGException):
    """Base exception for document-related errors."""
    pass


class DocumentNotFoundError(DocumentError):
    """Raised when a document is not found."""
    
    def __init__(self, document_id: str):
        super().__init__(f"Document not found: {document_id}")


class DocumentProcessingError(DocumentError):
    """Raised when document processing fails."""
    
    def __init__(self, filename: str, reason: str):
        super().__init__(
            f"Failed to process document '{filename}': {reason}",
            details={"filename": filename, "reason": reason}
        )


class UnsupportedDocumentTypeError(DocumentError):
    """Raised when document type is not supported."""
    
    def __init__(self, file_type: str):
        super().__init__(
            f"Unsupported document type: {file_type}",
            details={"supported_types": ["pdf", "docx", "doc", "txt"]}
        )


class FileSizeLimitError(DocumentError):
    """Raised when file size exceeds limit."""
    
    def __init__(self, size_mb: float, max_size_mb: int):
        super().__init__(
            f"File size {size_mb:.1f}MB exceeds limit of {max_size_mb}MB",
            details={"size_mb": size_mb, "max_size_mb": max_size_mb}
        )


# RAG Pipeline Exceptions
class RAGError(LegalRAGException):
    """Base exception for RAG pipeline errors."""
    pass


class EmbeddingError(RAGError):
    """Raised when embedding generation fails."""
    
    def __init__(self, reason: str):
        super().__init__(f"Embedding generation failed: {reason}")


class RetrievalError(RAGError):
    """Raised when document retrieval fails."""
    
    def __init__(self, reason: str):
        super().__init__(f"Document retrieval failed: {reason}")


class LLMError(RAGError):
    """Raised when LLM call fails."""
    
    def __init__(self, provider: str, reason: str):
        super().__init__(
            f"LLM call failed ({provider}): {reason}",
            details={"provider": provider}
        )


# Chat Exceptions
class ChatError(LegalRAGException):
    """Base exception for chat-related errors."""
    pass


class ChatNotFoundError(ChatError):
    """Raised when a chat session is not found."""
    
    def __init__(self, chat_id: str):
        super().__init__(f"Chat not found: {chat_id}")


class ChatAccessDeniedError(ChatError):
    """Raised when user doesn't have access to a chat."""
    
    def __init__(self, chat_id: str):
        super().__init__(f"Access denied to chat: {chat_id}")


# Routine Exceptions
class RoutineError(LegalRAGException):
    """Base exception for routine-related errors."""
    pass


class RoutineNotFoundError(RoutineError):
    """Raised when a routine is not found."""
    
    def __init__(self, routine_id: str):
        super().__init__(f"Routine not found: {routine_id}")


class RoutineExecutionError(RoutineError):
    """Raised when routine execution fails."""
    
    def __init__(self, routine_id: str, reason: str):
        super().__init__(
            f"Routine execution failed: {reason}",
            details={"routine_id": routine_id}
        )


# Case Exceptions
class CaseError(LegalRAGException):
    """Base exception for case-related errors."""
    pass


class CaseNotFoundError(CaseError):
    """Raised when a case is not found."""
    
    def __init__(self, case_id: str):
        super().__init__(f"Case not found: {case_id}")


# Query Exceptions
class QueryError(LegalRAGException):
    """Base exception for query-related errors."""
    pass


class SQLGenerationError(QueryError):
    """Raised when SQL generation from natural language fails."""
    
    def __init__(self, reason: str):
        super().__init__(f"Failed to generate SQL query: {reason}")


class SQLExecutionError(QueryError):
    """Raised when SQL query execution fails."""
    
    def __init__(self, reason: str):
        super().__init__(f"SQL execution error: {reason}")


# Storage Exceptions
class StorageError(LegalRAGException):
    """Base exception for storage-related errors."""
    pass


class S3UploadError(StorageError):
    """Raised when S3 upload fails."""
    
    def __init__(self, filename: str, reason: str):
        super().__init__(
            f"Failed to upload {filename} to S3: {reason}",
            details={"filename": filename}
        )


class LocalStorageError(StorageError):
    """Raised when local storage operation fails."""
    
    def __init__(self, operation: str, reason: str):
        super().__init__(f"Local storage {operation} failed: {reason}")
