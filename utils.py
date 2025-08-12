import json
from typing import Dict, Any
# We need to import the classes to allow type hinting for the functions
from models import UserRequest, ResponseType, Tone, Language, ResponseFormat
from agent_system import AIAgentSystem


def save_response_to_file(
    result: Dict[str, Any], filename: str = "generated_response.json"
):
    """
    Saves the response dictionary to a JSON file, ensuring UTF-8 encoding
    and handling potential errors during the file write process.
    """
    print(f"\nAttempting to save response to {filename}...")
    try:
        # 'encoding="utf-8"' is crucial for handling special characters and emojis.
        # 'ensure_ascii=False' tells json.dump to write characters like emojis directly.
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=4, ensure_ascii=False)
        print(f"Response successfully saved to {filename}")
    except Exception as e:
        # This will catch any error during the file writing and print it.
        print(f"FATAL: Could not save the response to file. Error: {e}")


def load_request_from_json(filename: str) -> UserRequest:
    """
    Loads a user request from a JSON file, assuming UTF-8 encoding.
    """
    with open(filename, "r", encoding="utf-8") as f:
        data = json.load(f)

    return UserRequest(
        fact_content=data["fact_content"],
        fact_type=data["fact_type"],
        response_type=ResponseType(data["response_type"]),
        tone=Tone(data["tone"]),
        language=Language(data["language"]),
        response_format=ResponseFormat(data["response_format"]),
    )


async def batch_process_requests(system: AIAgentSystem, requests_file: str):
    """
    Processes a batch of requests from a JSON file and saves the results.
    """
    with open(requests_file, "r", encoding="utf-8") as f:
        requests_data = json.load(f)

    results = []
    for i, request_data in enumerate(requests_data):
        print(f"\nProcessing request {i+1}/{len(requests_data)}...")

        user_request = UserRequest(**request_data)
        result = await system.process_request(user_request)
        results.append(result)

        # Use the robust save function
        save_response_to_file(result, f"batch_result_{i+1}.json")

    # Save the combined results
    with open("batch_results_combined.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nBatch processing complete! {len(results)} responses generated.")