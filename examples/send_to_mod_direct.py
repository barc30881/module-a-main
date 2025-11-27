# Example: Direct function call integration if MOD80/MOD60 are Python modules

def send_to_mod80_direct(batch_output):
    """
    Example direct function call to MOD80 Python module.
    Replace 'process_display_schedule_batch' with actual MOD80 function.
    """
    from mod80 import process_display_schedule_batch
    return process_display_schedule_batch(batch_output)


def send_to_mod60_direct(batch_output):
    """
    Example direct function call to MOD60 Python module.
    Replace 'process_newsletter_proposal_batch' with actual MOD60 function.
    """
    from mod60 import process_newsletter_proposal_batch
    return process_newsletter_proposal_batch(batch_output)
