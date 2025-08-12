import PyPDF2
from PIL import Image
import google.generativeai as genai
from io import BytesIO
import os
from models import ImageStyle
import mimetypes # Used to determine the correct image file extension
import requests # For Hugging Face API
from typing import Optional

class PDFExtractionTool:

    @staticmethod
    def extract_from_pdf(pdf_content: bytes) -> str:
        try:
            pdf_file = BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"

            return text.strip()
        except Exception as e:
            return f"Error extracting PDF: {str(e)}"


class ImageAnalysisTool:

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        # ❗ UPDATED: Using a currently supported vision model
        self.model = genai.GenerativeModel("gemini-1.5-flash-latest") 

    def extract_from_image(self, image_content: bytes) -> str:
        try:
            image = Image.open(BytesIO(image_content))
            prompt = "Extract all text from this image. If there's no text, describe what you see in detail."
            response = self.model.generate_content([prompt, image])
            return response.text
        except Exception as e:
            return f"Error analyzing image: {str(e)}"


class ComicDialogueGenerator:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-1.5-flash-latest")

    def generate_dialogue(self, scene_description: str) -> str:
        prompt = (
            f"You are helping create a comic book panel. Based on the following scene, generate 1-2 very short, "
            f"impactful dialogue lines (each max 6 words) that would be clearly readable in large white speech bubbles "
            f"with bold black text. The dialogue should be emotionally engaging and fit the comic book style.\n"
            f"Scene: {scene_description}\n"
            f"Format your response as simple dialogue lines, one per line."
        )
        response = self.model.generate_content(prompt)
        return response.text.strip() if response else ""


class HuggingFaceInferenceAPI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {"Authorization": f"Bearer {self.api_key}"}
        # Using a popular stable diffusion model for general image generation
        self.api_url = "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0"

    def generate_image(self, prompt: str, style: ImageStyle) -> bytes:
        style_description = {
            ImageStyle.REALISTIC: "A hyper-realistic, high-resolution photograph taken with a professional DSLR camera.",
            ImageStyle.CARTOON: "A vibrant and expressive cartoon illustration with bold, clean outlines.",
            ImageStyle.COMIC: "A professional comic book panel with bold black outlines, bright vibrant colors, dynamic composition, large white speech bubbles with bold readable black text, classic comic book art style with halftone patterns and dramatic lighting.",
            ImageStyle.DIGITAL_ART: "A stunning, high-definition digital painting with rich textures and vibrant colors.",
            ImageStyle.SKETCH: "A finely detailed, hand-drawn pencil sketch with intricate cross-hatching.",
            ImageStyle.PIXEL_ART: "A retro-style pixel art image with a limited color palette and crisp pixel definition.",
        }.get(style, "a digital art image of")

        full_prompt = f"{style_description} {prompt}"
        payload = {"inputs": full_prompt}
        print(f"Generating Hugging Face image with prompt: {full_prompt}")
        try:
            response = requests.post(self.api_url, headers=self.headers, json=payload)
            response.raise_for_status() # Raise an exception for HTTP errors
            return response.content
        except requests.exceptions.RequestException as e:
            print(f"Hugging Face API Request Error: {e}")
            if response is not None:
                print(f"Hugging Face API Response Status Code: {response.status_code}")
                print(f"Hugging Face API Response Content: {response.text}")
            raise # Re-raise the exception after logging


class ImageGenerationTool:
    """
    This tool now prioritizes Hugging Face for image generation across all styles,
    and falls back to Gemini if Hugging Face is unavailable or fails.
    """
    def __init__(self, gemini_api_key: str, huggingface_api_key: Optional[str] = None):
        genai.configure(api_key=gemini_api_key)
        self.gemini_model = genai.GenerativeModel("gemini-1.5-flash-latest")
        self.huggingface_api = HuggingFaceInferenceAPI(huggingface_api_key) if huggingface_api_key else None
        self.current_image_style = None # This might not be strictly necessary anymore if style is passed directly
        self.dialogue_generator = ComicDialogueGenerator(gemini_api_key)

    def set_image_style(self, style: ImageStyle):
            self.current_image_style = style

    def _process_gemini_response(self, response, prompt_hash_base: str) -> Optional[str]:
        """Helper to process Gemini API response and save image."""
        output_dir = "generated_images"
        os.makedirs(output_dir, exist_ok=True)

        if response.candidates:
            for candidate in response.candidates:
                if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                    for part in candidate.content.parts:
                        if hasattr(part, 'blob') and part.blob.mime_type.startswith("image/"):
                            image_data = part.blob.data
                            extension = mimetypes.guess_extension(part.blob.mime_type)
                            filename = f"Gemini_image_{hash(prompt_hash_base)}{extension}"
                            image_path = os.path.join(output_dir, filename)

                            with open(image_path, "wb") as f:
                                f.write(image_data)
                            
                            print(f"SUCCESS: Image from Gemini saved to '{image_path}'")
                            return image_path
                        elif hasattr(part, 'data') and hasattr(part, 'mime_type') and part.mime_type.startswith("image/"):
                            image_data = part.data
                            extension = mimetypes.guess_extension(part.mime_type)
                            filename = f"Gemini_image_{hash(prompt_hash_base)}{extension}"
                            image_path = os.path.join(output_dir, filename)

                            with open(image_path, "wb") as f:
                                f.write(image_data)
                            
                            print(f"SUCCESS: Image from Gemini saved to '{image_path}'")
                            return image_path
        
        if response.prompt_feedback:
            print(f"Gemini Prompt Feedback: {response.prompt_feedback}")
        return None # Indicate no image found

    def generate_image(self, prompt: str, style: ImageStyle, generated_caption: str = None) -> str:
        output_dir = "generated_images"
        os.makedirs(output_dir, exist_ok=True)

        # Enhanced comic dialogue handling for better readability
        if style == ImageStyle.COMIC:
            print("Generating enhanced comic dialogue for better readability...")
            if generated_caption:
                dialogue = self.dialogue_generator.generate_dialogue(generated_caption)
            else:
                dialogue = self.dialogue_generator.generate_dialogue(prompt)
            
            # Enhanced prompt for comic with specific instructions for readable text
            prompt = (f"{prompt}. IMPORTANT: Include large, prominent white speech bubbles with bold, "
                     f"clearly readable black text saying: '{dialogue}'. The speech bubbles should be "
                     f"positioned prominently in the image with high contrast and large font size for "
                     f"maximum readability. The text should be the focal point of the comic panel.")

        if self.huggingface_api:
            print(f"Attempting to generate image using Hugging Face with style: {style.value}")
            try:
                image_data = self.huggingface_api.generate_image(prompt, style)
                filename = f"HuggingFace_image_{hash(prompt)}_{style.value}.png" # Include style in filename
                image_path = os.path.join(output_dir, filename)
                with open(image_path, "wb") as f:
                    f.write(image_data)
                print(f"SUCCESS: Image from Hugging Face saved to '{image_path}'")
                return image_path
            except Exception as e:
                error_message = f"Error generating Hugging Face image: {str(e)}. Falling back to Gemini."
                print(error_message)
                # Fallback to Gemini if Hugging Face fails
                return self._generate_image_with_gemini(prompt, style)
        else:
            print("Hugging Face API not configured. Falling back to Gemini for image generation.")
            return self._generate_image_with_gemini(prompt, style)

    def _generate_image_with_gemini(self, prompt: str, style: ImageStyle) -> str:
        try:
            style_description = {
                ImageStyle.REALISTIC: "A hyper-realistic, high-resolution photograph taken with a professional DSLR camera.",
                ImageStyle.CARTOON: "A vibrant and expressive cartoon illustration with bold, clean outlines.",
                ImageStyle.COMIC: "A professional comic book panel with bold black outlines, bright colors, large white speech bubbles with bold readable black text clearly visible, classic comic book style with dramatic composition and high contrast text.",
                ImageStyle.DIGITAL_ART: "A stunning, high-definition digital painting with rich textures and vibrant colors.",
                ImageStyle.SKETCH: "A finely detailed, hand-drawn pencil sketch with intricate cross-hatching.",
                ImageStyle.PIXEL_ART: "A retro-style pixel art image with a limited color palette and crisp pixel definition.",
            }.get(style, "a digital art image of")

            full_prompt = f"{style_description} {prompt}"
            print(f"Generating Gemini image with prompt: {full_prompt}")

            response = self.gemini_model.generate_content(full_prompt)
            image_path = self._process_gemini_response(response, full_prompt)

            if image_path:
                return image_path
            else:
                print(f"WARNING: Initial Gemini image generation failed for prompt '{full_prompt}'. Trying simpler prompt.")
                # Fallback to a simpler prompt
                simple_prompt = prompt # Use the summarized English text without style description
                response_simple = self.gemini_model.generate_content(simple_prompt)
                image_path_simple = self._process_gemini_response(response_simple, simple_prompt)
                
                if image_path_simple:
                    print(f"SUCCESS: Image generated with simpler prompt: '{simple_prompt}'")
                    return image_path_simple
                else:
                    print(f"WARNING: Simpler Gemini image generation also failed for prompt '{simple_prompt}'.")
                    return "Error: Gemini API did not return image data for the given prompt. This might be due to content policy, model limitations, or an empty response."

        except Exception as e:
            error_message = f"Error generating Gemini image: {str(e)}"
            print(error_message)
            return error_message