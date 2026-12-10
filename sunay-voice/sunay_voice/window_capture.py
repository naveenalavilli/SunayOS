"""Read a bounded excerpt from the active AT-SPI window on request."""
from collections import deque

MAX_NODES = 160
MAX_TEXT = 3000


def children(node, limit):
    for index in range(min(limit, node.get_child_count())):
        child = node.get_child_at_index(index)
        if child is not None:
            yield child


def capture_active_window(atspi):
    desktop = atspi.get_desktop(0)
    if desktop is None:
        raise ValueError("No accessible desktop session was found.")
    window_roles = {atspi.Role.FRAME, atspi.Role.WINDOW, atspi.Role.DIALOG}
    candidates = [
        window
        for app in children(desktop, 32)
        for window in children(app, 24)
        if window.get_role() in window_roles
        and window.get_state_set().contains(atspi.StateType.ACTIVE)
    ]
    if len(candidates) != 1:
        raise ValueError("Focus one accessible window and try again.")
    queue = deque(candidates)
    snippets = []
    remaining = MAX_TEXT
    for _ in range(MAX_NODES):
        if not queue or remaining <= 0:
            break
        node = queue.popleft()
        state = node.get_state_set()
        if (node.get_role() == atspi.Role.PASSWORD_TEXT
                or state.contains(atspi.StateType.EDITABLE)
                or not state.contains(atspi.StateType.SHOWING)):
            continue
        text_iface = node.get_text_iface()
        text = (text_iface.get_text(0, min(512, text_iface.get_character_count()))
                if text_iface is not None else node.get_name())
        if excerpt := (text or "").strip()[:remaining]:
            if excerpt not in snippets:
                snippets.append(excerpt)
                remaining -= len(excerpt) + 1
        queue.extend(children(node, min(16, MAX_NODES - len(queue))))
    if not snippets:
        raise ValueError("The active window did not expose readable text.")
    return "\n".join(snippets)


def read_window():
    try:
        import gi

        gi.require_version("Atspi", "2.0")
        from gi.repository import Atspi, GLib
    except (ImportError, ValueError) as exc:
        raise ValueError("Window capture requires a Linux AT-SPI desktop session.") from exc
    try:
        Atspi.init()
        return capture_active_window(Atspi)
    except GLib.Error as exc:
        raise ValueError("The active window could not be read through accessibility.") from exc
