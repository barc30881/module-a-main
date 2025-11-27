import requests
from MLOps_Pipeline.config.mod60_schema import MOD60BatchOutput

def send_to_mod60(batch_output: MOD60BatchOutput, mod60_api_url: str, auth_token: str):
    """
    Sends MOD60 batch output to the MOD60 API endpoint.
    Args:
        batch_output: MOD60BatchOutput object
        mod60_api_url: API endpoint URL for MOD60
        auth_token: Bearer token for authentication
    Returns:
        Response JSON from MOD60 API
    """
    payload = batch_output.model_dump_json()
    headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
    response = requests.post(mod60_api_url, data=payload, headers=headers)
    response.raise_for_status()
    return response.json()
