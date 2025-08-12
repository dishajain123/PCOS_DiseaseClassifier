from models import UserRequest, ResponseType, Tone, Language, ResponseFormat, ImageStyle
from typing import Dict, Any


async def collect_user_input() -> UserRequest:
    print("=== AI Response Generation System ===\n")

    fact_type = input(
        "Is your fact a (1) PDF, (2) Image, or (3) Text? Enter 1, 2, or 3: "
    ).strip()

    if fact_type == "1":
        file_path = input("Enter PDF file path: ").strip()
        try:
            with open(file_path, "rb") as f:
                fact_content = f.read()
            fact_type = "pdf"
        except FileNotFoundError:
            print("File not found. Using text input instead.")
            fact_content = input("Enter your fact/text: ").strip()
            fact_type = "text"
    elif fact_type == "2":
        file_path = input("Enter image file path: ").strip()
        try:
            with open(file_path, "rb") as f:
                fact_content = f.read()
            fact_type = "image"
        except FileNotFoundError:
            print("File not found. Using text input instead.")
            fact_content = input("Enter your fact/text: ").strip()
            fact_type = "text"
    else:
        fact_content = input("Enter your fact/text: ").strip()
        fact_type = "text"

    print("\nResponse type:")
    print("1. Support")
    print("2. Defensive")
    response_type_input = input("Choose (1 or 2): ").strip()
    response_type = (
        ResponseType.SUPPORT if response_type_input == "1" else ResponseType.DEFENSIVE
    )

    print("\nTone:")
    print("1. Serious")
    print("2. Humorous")
    print("3. Sarcastic")
    print("4. Neutral")
    tone_input = input("Choose (1-4): ").strip()
    tone_map = {
        "1": Tone.SERIOUS,
        "2": Tone.HUMOROUS,
        "3": Tone.SARCASTIC,
        "4": Tone.NEUTRAL,
    }
    tone = tone_map.get(tone_input, Tone.NEUTRAL)

    print("\nLanguage:")
    print("1. English")
    print("2. Hindi")
    print("3. Marathi")
    lang_input = input("Choose (1-3): ").strip()
    lang_map = {"1": Language.ENGLISH, "2": Language.HINDI, "3": Language.MARATHI}
    language = lang_map.get(lang_input, Language.ENGLISH)

    print("\nResponse format:")
    print("1. Twitter")
    print("2. Newspaper")
    print("3. Website")
    print("4. Instagram")
    print("5. Facebook")
    format_input = input("Choose (1-5): ").strip()
    format_map = {
        "1": ResponseFormat.TWITTER,
        "2": ResponseFormat.NEWSPAPER,
        "3": ResponseFormat.WEBSITE,
        "4": ResponseFormat.INSTAGRAM,
        "5": ResponseFormat.FACEBOOK,
    }
    response_format = format_map.get(format_input, ResponseFormat.TWITTER)

    generate_image = (
        input("\nDo you want to generate an image with the response? (y/n): ")
        .strip()
        .lower()
    )
    if generate_image == "y":
        generate_image = True
        print("\nImage Style:")
        print("1. Realistic")
        print("2. Cartoon")
        print("3. Comic")
        print("4. Digital Art")
        print("5. Sketch")
        print("6. Pixel Art")
        style_input = input("Choose (1-6): ").strip()
        style_map = {
            "1": ImageStyle.REALISTIC,
            "2": ImageStyle.CARTOON,
            "3": ImageStyle.COMIC,
            "4": ImageStyle.DIGITAL_ART,
            "5": ImageStyle.SKETCH,
            "6": ImageStyle.PIXEL_ART,
        }
        image_style = style_map.get(style_input, ImageStyle.REALISTIC)
    else:
        generate_image = False
        image_style = None

    return UserRequest(
        fact_content=fact_content,
        fact_type=fact_type,
        response_type=response_type,
        tone=tone,
        language=language,
        response_format=response_format,
        generate_image=generate_image,
        image_style=image_style,
    )


def display_result(result: Dict[str, Any]):
    """Display the final result to user"""
    print("\n" + "=" * 50)
    print("GENERATED RESPONSE")
    print("=" * 50)
    print(f"Format: {result['format']}")
    print(f"Language: {result['language']}")
    print(f"Tone: {result['tone']}")
    print(f"Type: {result['response_type']}")
    print("\nResponse:")
    print("-" * 50)
    if "image_path" in result and result["image_path"]:
        print(f"\nGenerated Image saved to: {result['image_path']}")
        print("-" * 50)
    print(result["response"])
    print("-" * 50)
