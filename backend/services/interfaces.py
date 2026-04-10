"""Service interfaces (ABCs).

Interface Segregation: each service has its own minimal interface.
Dependency Inversion: routers depend on these abstractions, not implementations.

Note: client_ip / rate limiting is handled at the HTTP layer via
Depends(check_rate_limit), so services are free from transport concerns.
"""
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, BinaryIO, Dict, List, Optional, Tuple

from backend.models.user import User
from backend.schemas.auth import UserRegister, UserLogin


class IAuthService(ABC):
    @abstractmethod
    async def register(self, user_data: UserRegister) -> User: ...

    @abstractmethod
    async def authenticate(self, user_data: UserLogin) -> Optional[User]: ...

    @abstractmethod
    async def create_tokens(self, user: User) -> Tuple[str, str]: ...

    @abstractmethod
    async def refresh_access_token(self, refresh_token: str) -> str: ...

    @abstractmethod
    async def get_user_by_id(self, user_id: int) -> Optional[User]: ...


class IBarcodeService(ABC):
    @abstractmethod
    async def parse_barcode_web(self, barcode: int) -> Optional[str]: ...

    @abstractmethod
    async def parse_barcode_llm(self, barcode: int) -> Optional[str]: ...

    @abstractmethod
    async def parse_waste(self, product_desc: str) -> Dict[str, Any]: ...

    @abstractmethod
    async def generate_disposal_instructions(
        self, name: str, params: Dict[str, str]
    ) -> Dict[str, Any]: ...


class IImageService(ABC):
    @abstractmethod
    async def analyze_waste(self, image_base64: str) -> Dict[str, Any]: ...

    @abstractmethod
    async def detect_barcode(self, image_base64: str) -> Dict[str, Any]: ...


class IVoiceAgentService(ABC):
    @abstractmethod
    async def transcribe(
        self, audio_file: BinaryIO, filename: str, content_type: str
    ) -> str: ...

    @abstractmethod
    async def chat_stream(
        self, messages: List[Dict[str, str]]
    ) -> AsyncGenerator[str, None]: ...


class IHistoryService(ABC):
    @abstractmethod
    async def save(self, user_id: int, categories: List[str]) -> bool: ...

    @abstractmethod
    async def get_summary(self, user_id: int) -> Dict[str, int]: ...
