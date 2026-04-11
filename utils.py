import logging
import time
import functools

logger = logging.getLogger(__name__)

def retry(max_attempts=3, delay=1, backoff=2):
    """Decorator for retrying functions with exponential backoff"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            curr_delay = delay
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    if attempts >= max_attempts:
                        logger.error(f"Max attempts reached for {func.__name__}: {e}")
                        raise
                    logger.warning(f"Attempt {attempts} failed for {func.__name__}: {e}. Retrying in {curr_delay}s...")
                    time.sleep(curr_delay)
                    curr_delay *= backoff
        return wrapper
    return decorator
