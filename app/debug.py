# debug.py

class DebugConfig:
    ENABLED = True        # Master switch for all debug output

    # Module-level toggles
    SHOW_PIPELINE = True
    SHOW_ROUTER = True
    SHOW_RAG = True
    SHOW_WRITER = True
    SHOW_RAW_LLM = True
    SHOW_MEMORY = True

def debug_print(flag: bool, *args):
    """
    Centralized debug printing.
    Only prints if DebugConfig.ENABLED and the specific flag is True.
    Handles encoding errors gracefully for Windows console.
    """
    if DebugConfig.ENABLED and flag:
        try:
            print(*args)
        except UnicodeEncodeError:
            # Fallback: encode to ASCII with error handling for Windows console
            encoded_args = []
            for arg in args:
                if isinstance(arg, str):
                    encoded_args.append(arg.encode('ascii', 'ignore').decode('ascii'))
                else:
                    encoded_args.append(str(arg).encode('ascii', 'ignore').decode('ascii'))
            print(*encoded_args)
