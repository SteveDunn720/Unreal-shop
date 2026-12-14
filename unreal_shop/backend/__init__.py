from .core import ImporterBackend


def editor_module():
    """Return the real editor module, not an external stub."""
    try:
        import unreal
    except ModuleNotFoundError as exc:
        if exc.name != 'unreal':
            raise
        return None
    if callable(getattr(unreal, 'register_slate_post_tick_callback', None)) and callable(getattr(unreal, 'get_editor_subsystem', None)):
        return unreal
    return None


def get_backend(*, mock=False) -> ImporterBackend:
    if not mock and editor_module() is not None:
        from .unreal import UnrealBackend
        return UnrealBackend()
    from .mock import MockBackend
    return MockBackend()
