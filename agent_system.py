from typing import Dict, Any, Optional
import time
import random

import google.generativeai as genai # Import google.generativeai
from agno.agent import Agent
from agno.models.google import Gemini
from agno.team import Team

from models import UserRequest, ResponseFormat, ImageStyle, Language
from tools import PDFExtractionTool, ImageAnalysisTool, ImageGenerationTool
from PIL import Image, ImageDraw, ImageFont


class AIAgentSystem:

    def _run_with_retry(self, agent_or_model, prompt, max_retries=5, initial_delay=1.0, backoff_factor=2.0):
        delay = initial_delay
        for attempt in range(max_retries):
            try:
                if isinstance(agent_or_model, Agent):
                    response = agent_or_model.run(prompt)
                    return response
                else: # Assuming it's a genai.GenerativeModel
                    response = agent_or_model.generate_content(prompt)
                    return response
            except Exception as e:
                if "503" in str(e) and attempt < max_retries - 1:
                    print(f"WARNING  Attempt {attempt + 1}/{max_retries} failed with 503 error. Retrying in {delay:.2f} seconds...")
                    time.sleep(delay + random.uniform(0, 1))
                    delay *= backoff_factor
                else:
                    print(f"ERROR    Failed after {attempt + 1} attempts. Last error: {e}")
                    raise e

    def __init__(self, gemini_api_key: str, huggingface_api_key: Optional[str] = None):
        # We only need the single Gemini API key for all tools.
        self.gemini_api_key = gemini_api_key
        self.huggingface_api_key = huggingface_api_key

        # ❗ UPDATED: Using a currently supported model, like 'gemini-1.5-flash-latest'
        # The 'agno.models.google.Gemini' wrapper does not need the model_name argument.
        self.gemini_model = Gemini(api_key=self.gemini_api_key)

        self.pdf_tool = PDFExtractionTool()
        self.image_tool = ImageAnalysisTool(gemini_api_key)
        # The ImageGenerationTool is now also initialized with the Gemini API key.
        self.image_generation_tool = ImageGenerationTool(
            gemini_api_key=self.gemini_api_key,
            huggingface_api_key=self.huggingface_api_key
        )

        self.data_extractor = Agent(
            name="Data Extractor",
            role="Extract and preprocess data from various sources (PDF, images, text)",
            model=self.gemini_model,
            instructions=[
                "Extract all relevant information from the provided content",
                "Clean and structure the extracted data",
                "Identify key facts, figures, and claims",
            ],
        )

        self.content_analyzer = Agent(
            name="Content Analyzer",
            role="Analyze extracted content for key insights and potential responses",
            model=self.gemini_model,
            instructions=[
                "Identify main points, claims, and arguments.",
                "Analyze sentiment and tone.",
                "Find potential counterarguments and supporting evidence.",
                "Structure analysis in a clear, actionable format.",
                "IMPORTANT: Provide only the final, chosen analysis. Do not list multiple options or conversational text.",
            ],
        )

        self.response_generator = Agent(
            name="Response Generator",
            role="Generate responses based on analysis with specified tone and format",
            model=self.gemini_model,
            instructions=[
                "Generate responses that match the requested tone and format",
                "Ensure responses are appropriate for the target platform",
                "Maintain consistency with the specified response type (support/defensive)",
                "IMPORTANT: Your final output must ONLY be the response itself, without any conversational text.",
            ],
        )

        self.translator = Agent(
            name="Translator",
            role="Translate content to specified languages while maintaining tone and context",
            model=self.gemini_model,
            instructions=[
                "Translate accurately while preserving original meaning",
                "Maintain the same tone and style in translation",
                "Ensure cultural appropriateness for target language",
                "If the requested language is the same as the input language (e.g., English to English), simply return the input content without any changes.",
            ],
        )

        self.agent_team = Team(
            mode="coordinate",
            members=[
                self.data_extractor,
                self.content_analyzer,
                self.response_generator,
                self.translator,
            ],
            model=self.gemini_model,
            success_criteria="A final, well-crafted response that meets all user requirements for tone, format, and language has been generated.",
            instructions=[
                "You are an expert project manager. Your goal is to manage your team of agents to fulfill the user's request.",
                "Execute the plan step-by-step, passing the output of one agent to the input of the next.",
                "Do not ask for information that is already provided in the prompt.",
                "Ensure the final output from the Response Generator is clean and does not contain any extra conversational text.",
            ],
        )

    def extract_data(self, user_request: UserRequest) -> str:
        if user_request.fact_type == "pdf":
            return self.pdf_tool.extract_from_pdf(user_request.fact_content)
        elif user_request.fact_type == "image":
            return self.image_tool.extract_from_image(user_request.fact_content)
        else:
            return user_request.fact_content

    def get_format_guidelines(self, format_type: ResponseFormat) -> str:
        guidelines = {
            ResponseFormat.TWITTER: (
                "Generate a concise tweet, strictly under 280 characters. "
                "Use 2-3 highly relevant and trending hashtags. "
                "Include a clear call to action or thought-provoking question. "
                "Maintain a direct and impactful tone suitable for quick consumption. "
                "Consider using a thread format if the content is complex, breaking it into multiple short tweets (e.g., 1/N, 2/N)."
            ),
            ResponseFormat.NEWSPAPER: (
                "Write in a formal, objective, and journalistic style. "
                "Include a compelling headline. "
                "Structure the content using the inverted pyramid style (most important information first). "
                "Focus on facts and avoid personal opinions. "
                "Use clear, concise language appropriate for a broad readership."
            ),
            ResponseFormat.WEBSITE: (
                "Create web-friendly content with short paragraphs and clear headings/subheadings. "
                "Use bullet points or numbered lists for readability. "
                "Incorporate keywords naturally for potential SEO benefits. "
                "Aim for an informative yet engaging tone. "
                "Consider a clear call to action or next steps for the reader."
            ),
            ResponseFormat.INSTAGRAM: (
                "Craft an engaging and visually appealing caption. "
                "Use relevant emojis to break up text and convey emotion. "
                "Include 5-10 relevant and popular hashtags. "
                "Maintain a conversational and authentic tone. "
                "Encourage interaction with a question or call to action in the caption. "
                "Consider a storytelling approach if applicable."
            ),
            ResponseFormat.FACEBOOK: (
                "Write a comprehensive and engaging post. "
                "Can be longer than Twitter, allowing for more detail. "
                "Encourage discussion and community interaction with questions. "
                "Include a clear call to action (e.g., 'Learn more', 'Share your thoughts'). "
                "Maintain a friendly and conversational tone."
            ),
        }
        return guidelines.get(format_type, "")

    async def process_request(self, user_request: UserRequest) -> Dict[str, Any]:
        print("\nProcessing your request...\n")
        
        # Pass the image_style to the image generation tool
        self.image_generation_tool.set_image_style(user_request.image_style)

        print("Extracting data...")
        extracted_text = self.extract_data(user_request)

        comprehensive_prompt = f"""
        **Objective:** Create a response based on the provided content and requirements.

        **Team, here is your workflow:**

        1.  **Data Extractor:** Your input is the 'Original Content' below. Analyze it and extract the key facts, figures, and main ideas. Pass this summary to the Content Analyzer.

        2.  **Content Analyzer:** Take the summary from the Data Extractor. Analyze the main points and sentiment to identify the best angles for a response. Pass your analysis to the Response Generator.

        3.  **Response Generator:** Take the analysis. Generate a response that strictly follows all the 'Requirements' listed below.

        4.  **Translator:** If the requested language is not English, take the generated response and translate it. Otherwise, do nothing.

        ---
        **Original Content:**
        ```
        {extracted_text}
        ```
        ---
        **Requirements:**
        - **Response Type:** {user_request.response_type.value}
        - **Tone:** {user_request.tone.value}
        - **Language:** {user_request.language.value}
        - **Format:** {user_request.response_format.value}
        - **Format Guidelines:** {self.get_format_guidelines(user_request.response_format)}
        ---

        Begin execution.
        """

        print("Processing through AI agents...")

        # Step 1: Data Extraction
        data_extraction_prompt = f"Extract the key facts, figures, and main ideas from the following content:\n\n{extracted_text}"
        data_extractor_response = self._run_with_retry(self.data_extractor, data_extraction_prompt)
        extracted_data = data_extractor_response.content
        print(f"Data Extractor Output: {extracted_data}")

        # Step 2: Content Analysis
        content_analysis_prompt = f"Analyze the following extracted data for key insights and potential response angles, considering the user's requirements:\n\n{extracted_data}\n\nRequirements:\n- Response Type: {user_request.response_type.value}\n- Tone: {user_request.tone.value}\n- Language: {user_request.language.value}\n- Format: {user_request.response_format.value}\n- Format Guidelines: {self.get_format_guidelines(user_request.response_format)}"
        content_analyzer_response = self._run_with_retry(self.content_analyzer, content_analysis_prompt)
        analysis_result = content_analyzer_response.content
        print(f"Content Analyzer Output: {analysis_result}")

        # Step 3: Response Generation
        response_generation_prompt = f"Generate a response based on the following analysis and requirements. IMPORTANT: Your final output must ONLY be the response itself, without any conversational text.\n\nAnalysis: {analysis_result}\n\nRequirements:\n- Response Type: {user_request.response_type.value}\n- Tone: {user_request.tone.value}\n- Language: {user_request.language.value}\n- Format: {user_request.response_format.value}\n- Format Guidelines: {self.get_format_guidelines(user_request.response_format)}"
        response_generator_response = self._run_with_retry(self.response_generator, response_generation_prompt)
        generated_response_text = response_generator_response.content
        print(f"Response Generator Output (before translation): {generated_response_text}")

        # Step 4: Translation (if necessary)
        final_text_response = generated_response_text
        if user_request.language != Language.ENGLISH:
            translation_prompt = f"Translate the following text to {user_request.language.value} while maintaining the original tone and context:\n\n{generated_response_text}"
            translator_response = self._run_with_retry(self.translator, translation_prompt)
            final_text_response = translator_response.content
            print(f"Translator Output: {final_text_response}")

        print(f"Final text response from agent: {final_text_response}")

        image_path = None
        if hasattr(user_request, 'generate_image') and user_request.generate_image and final_text_response:
            print("Generating concise English prompt for image generation...")
            # Use a direct google.generativeai model for summarizing the prompt
            # This bypasses the agno.Gemini wrapper which doesn't have a direct 'run' method for this purpose
            
            # ❗ UPDATED: Using a currently supported model for direct `genai` calls
            text_model_for_prompt = genai.GenerativeModel("gemini-1.5-flash-latest")
            
            # Determine if conversational text should be included based on image style
            include_conversational_text = user_request.image_style == ImageStyle.COMIC
            conversational_instruction = "Include conversational text and dialogue if relevant to the content." if include_conversational_text else "Do not include any conversational text."

            image_prompt_generation_instruction = (
                f"Summarize the following text into a concise, descriptive English prompt suitable for generating an image. "
                f"Focus on the core visual elements and sentiment. {conversational_instruction} Just provide the prompt.\n\n"
                f"Text to summarize: {analysis_result}\n\n"
                f"Additional context (translated caption): {final_text_response}"
            )
            
            image_prompt_response_content = self._run_with_retry(text_model_for_prompt, image_prompt_generation_instruction)
            
            if image_prompt_response_content.parts:
                image_generation_prompt = "".join(part.text for part in image_prompt_response_content.parts).strip()
            else:
                image_generation_prompt = ""
            print(f"Generated Image Prompt: {image_generation_prompt}")

            print("Generating image...")
            image_path = self.image_generation_tool.generate_image(
                prompt=image_generation_prompt, 
                style=user_request.image_style,
                generated_caption=final_text_response
            )

            # Fallback if image generation fails
            if "Error: No image data found" in image_path:
                print(f"WARNING: Image generation failed for prompt '{image_generation_prompt}'. Generating placeholder image.")
                # Create a simple placeholder image
                placeholder_filename = f"placeholder_image_{random.randint(0, 10000000000000000000)}.png"
                placeholder_path = os.path.join("generated_images", placeholder_filename)
                try:
                    img = Image.new('RGB', (400, 300), color = (73, 109, 137))
                    d = ImageDraw.Draw(img)
                    fnt = ImageFont.truetype("arial.ttf", 20) # Use a common font
                    text = "Image Not Available"
                    text_width, text_height = d.textsize(text, font=fnt)
                    d.text(((400-text_width)/2, (300-text_height)/2), text, font=fnt, fill=(255, 255, 255))
                    img.save(placeholder_path)
                    image_path = placeholder_path
                    print(f"SUCCESS: Placeholder image saved to '{placeholder_path}'")
                except Exception as e:
                    print(f"ERROR: Could not generate placeholder image: {str(e)}")
                    image_path = None # Ensure image_path is None if placeholder also fails

        return {
            "response": final_text_response,
            "format": user_request.response_format.value,
            "language": user_request.language.value,
            "tone": user_request.tone.value,
            "response_type": user_request.response_type.value,
            "extracted_text": extracted_text,
            "image_path": image_path,
        }
