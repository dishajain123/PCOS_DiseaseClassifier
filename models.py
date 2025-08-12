from enum import Enum
from dataclasses import dataclass
from typing import Dict, Optional, Union


class ResponseType(Enum):
    SUPPORT = "support"
    DEFENSIVE = "defensive"


class Tone(Enum):
    SERIOUS = "serious"
    HUMOROUS = "humorous"
    SARCASTIC = "sarcastic"
    NEUTRAL = "neutral"


class Language(Enum):
    ENGLISH = "english"
    HINDI = "hindi"
    MARATHI = "marathi"


class ResponseFormat(Enum):
    TWITTER = "twitter"
    NEWSPAPER = "newspaper"
    WEBSITE = "website"
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"


class ImageStyle(Enum):
    REALISTIC = "realistic"
    CARTOON = "cartoon"
    COMIC = "comic"
    DIGITAL_ART = "digital art"
    SKETCH = "sketch"
    PIXEL_ART = "pixel art"


@dataclass
class UserRequest:

    fact_content: Union[str, bytes]
    fact_type: str  # 'pdf', 'image', or 'text'
    response_type: ResponseType
    tone: Tone
    language: Language
    response_format: ResponseFormat
    extracted_text: Optional[str] = None
    analysis: Optional[Dict] = None
    generated_response: Optional[str] = None
    generated_image: Optional[bytes] = None
    image_style: Optional[ImageStyle] = None
    generate_image: bool = False
