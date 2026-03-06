"""
Claude API client for LLM operations.
"""

from typing import AsyncIterator
import anthropic

from app.config import settings
from app.core.exceptions import LLMError
from app.services.llm.prompts import ASSISTANT_SYSTEM_PROMPT


class ClaudeService:
    """Client for Claude API interactions."""
    
    def __init__(self):
        self._client: anthropic.AsyncAnthropic | None = None
    
    @property
    def client(self) -> anthropic.AsyncAnthropic:
        if self._client is None:
            if not settings.anthropic_api_key:
                raise LLMError("claude", "API key not configured")
            self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client
    
    async def generate(
        self,
        query: str,
        context: str = "",
        system_prompt: str | None = None,
        max_tokens: int = 2000,
        temperature: float = 0.3
    ) -> str:
        """
        Generate a response using Claude.
        
        Args:
            query: User query
            context: Retrieved document context
            system_prompt: Optional custom system prompt
            max_tokens: Maximum response tokens
            temperature: Response randomness
            
        Returns:
            Generated response text
        """
        system = system_prompt or ASSISTANT_SYSTEM_PROMPT
        
        if context:
            user_message = f"""Based on the following document excerpts, please answer the question.

DOCUMENT EXCERPTS:
{context}

QUESTION: {query}

Please provide a comprehensive answer based on the documents. Cite specific sections when possible."""
        else:
            user_message = query
        
        try:
            response = await self.client.messages.create(
                model=settings.default_claude_model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=[{"role": "user", "content": user_message}]
            )
            
            return response.content[0].text
            
        except anthropic.APIError as e:
            raise LLMError("claude", str(e))
    
    async def generate_with_history(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None,
        max_tokens: int = 2000,
        temperature: float = 0.3
    ) -> str:
        """
        Generate response with conversation history.
        
        Args:
            messages: List of {"role": "user"|"assistant", "content": str}
            system_prompt: Optional custom system prompt
            max_tokens: Maximum response tokens
            temperature: Response randomness
            
        Returns:
            Generated response text
        """
        system = system_prompt or ASSISTANT_SYSTEM_PROMPT
        
        try:
            response = await self.client.messages.create(
                model=settings.default_claude_model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=messages
            )
            
            return response.content[0].text
            
        except anthropic.APIError as e:
            raise LLMError("claude", str(e))
    
    async def stream_generate(
        self,
        query: str,
        context: str = "",
        system_prompt: str | None = None,
        max_tokens: int = 2000,
        temperature: float = 0.3
    ) -> AsyncIterator[str]:
        """
        Stream a response using Claude.
        
        Args:
            query: User query
            context: Retrieved document context
            system_prompt: Optional custom system prompt
            max_tokens: Maximum response tokens
            temperature: Response randomness
            
        Yields:
            Response text chunks
        """
        system = system_prompt or ASSISTANT_SYSTEM_PROMPT
        
        if context:
            user_message = f"""Based on the following document excerpts, please answer the question.

DOCUMENT EXCERPTS:
{context}

QUESTION: {query}

Please provide a comprehensive answer based on the documents. Cite specific sections when possible."""
        else:
            user_message = query
        
        try:
            async with self.client.messages.stream(
                model=settings.default_claude_model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
                messages=[{"role": "user", "content": user_message}]
            ) as stream:
                async for text in stream.text_stream:
                    yield text
                    
        except anthropic.APIError as e:
            raise LLMError("claude", str(e))
    
    async def analyze_document(
        self,
        document_text: str,
        analysis_type: str = "summary"
    ) -> str:
        """
        Analyze a document.

        Args:
            document_text: Full document text
            analysis_type: Type of analysis (summary, key_terms, entities, etc.)

        Returns:
            Analysis result
        """
        # CUSTOMIZATION: Add domain-specific analysis types here
        prompts = {
            "summary": "Provide a concise summary of this document, highlighting key points.",
            "key_terms": "Extract and explain the key terms and definitions from this document.",
            "entities": "Identify all people, organizations, and key entities mentioned in this document.",
            "dates": "Extract all important dates, deadlines, and time periods from this document.",
            "action_items": "List all action items, obligations, and next steps from this document.",
            "metrics": "Extract all numerical data, metrics, and measurements from this document."
        }
        
        prompt = prompts.get(analysis_type, prompts["summary"])
        
        return await self.generate(
            query=prompt,
            context=document_text[:15000],
            temperature=0.2
        )


claude_service = ClaudeService()
