"""Klondike Bound: Winnipeg to the gold fields, 1897."""


def main(window: bool = False) -> None:
    from .ui.app import App
    App(fullscreen=not window).run()
