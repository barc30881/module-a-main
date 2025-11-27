import requests
from MLOps_Pipeline.config.mod80_schema import MOD80BatchOutput

def send_to_mod80(batch_output: MOD80BatchOutput, mod80_api_url: str, auth_token: str):
    """
    Sends MOD80 batch output to the MOD80 API endpoint.
    Args:
        batch_output: MOD80BatchOutput object
        mod80_api_url: API endpoint URL for MOD80
        auth_token: Bearer token for authentication
    Returns:
        Response JSON from MOD80 API
    """
    payload = batch_output.model_dump_json()
    headers = {"Authorization": f"Bearer {auth_token}", "Content-Type": "application/json"}
    response = requests.post(mod80_api_url, data=payload, headers=headers)
    response.raise_for_status()
    return response.json()
